from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect
from rest_framework.decorators import api_view
from .utils import run_extraction_simulation_simple as run_extraction_simulation
from digital_twin.calculations.extraction_model import multi_solute_extraction_curve
from .models import (
    Compound,
    SimulationRun,
    SimulationRunCompound,
    CompoundExtractionResult,
    SimulationAggregateResult,
    SimulationVisualization,
    PlantMaterial,
    SimulationTimeSeries,
)
from .serializers import SimulationAggregateResultSerializer
import numpy as np
from digital_twin.calculations.thermo_calcs import debug_compound_properties
import json

def home(request):
    return HttpResponse("Welcome to the Digital Twin Application!")

def redirect_to_admin(request):
    return redirect('/admin/')

@api_view(['GET'])
def get_compounds(request):
    try:
        compounds = Compound.objects.all()
        return JsonResponse({
            'compounds': [
                {
                    'id': compound.id,
                    'name': compound.name,
                    'compound_type': compound.compound_type,
                    'chemical_class': compound.chemical_class
                } for compound in compounds
            ]
        })
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@api_view(['POST'])
def run_extraction(request):
    """
    Run an extraction simulation with the given parameters.
    
    Parameters:
    - plant_material: Details about the plant material
    - solvent_id: ID of the solvent to use
    - solvent_volume: Volume of solvent in liters
    - temperature: System temperature in Celsius
    - pressure: System pressure in bar
    - duration: Total extraction time in minutes
    - time_step: Time step for simulation in minutes
    - solutes: Array of solute IDs and concentrations
    """
    try:
        print("Received extraction request with data:", request.data)
        
        # Extract parameters from request
        plant_material_data = request.data.get('plant_material', {})
        solvent_id = request.data.get('solvent_id')
        solvent_volume = request.data.get('solvent_volume')
        temperature = request.data.get('temperature', 25.0)
        pressure = request.data.get('pressure', 1.0)
        duration = request.data.get('duration', 10.0)
        time_step = request.data.get('time_step', 0.5)
        solutes_data = request.data.get('solutes', [])
        
        # Print debugging info
        print(f"Solvent ID: {solvent_id}")
        print(f"Solvent Volume: {solvent_volume}")
        print(f"Temperature: {temperature}")
        print(f"Pressure: {pressure}")
        print(f"Duration: {duration}")
        print(f"Time Step: {time_step}")
        print(f"Solutes: {solutes_data}")
        
        # Validate required parameters
        if not solvent_id:
            return Response({"error": "solvent_id is required"}, status=400)
        if not solvent_volume:
            return Response({"error": "solvent_volume is required"}, status=400)
        if not plant_material_data:
            return Response({"error": "plant_material details are required"}, status=400)
            
        # Add more detailed logging
        import traceback
        
        print("\nStarting extraction simulation:")
        print("1. Creating plant material...")
        try:
            plant_material = PlantMaterial.objects.create(
                strain=plant_material_data.get('strain', 'Unknown'),
                mass=plant_material_data.get('mass', 100),
                particle_size=plant_material_data.get('particle_size', 0.5),
                bed_porosity=plant_material_data.get('bed_porosity', 0.4),
                effective_diffusivity=plant_material_data.get('effective_diffusivity', 1e-9),
                cannabinoid_percentage=plant_material_data.get('cannabinoid_percentage', 0.15)
            )
            print(f"   Created plant material id={plant_material.id}")
        except Exception as e:
            print(f"Error creating plant material: {str(e)}")
            print(traceback.format_exc())
            return JsonResponse({"error": f"Error creating plant material: {str(e)}"}, status=500)
        
        print("2. Getting solvent...")
        try:
            solvent = Compound.objects.get(id=solvent_id)
            print(f"   Found solvent: {solvent.name}")
            if solvent_id:
                debug_compound_properties(solvent_id)
        except Compound.DoesNotExist:
            print(f"Solvent with ID {solvent_id} not found")
            return JsonResponse({"error": f"Solvent with ID {solvent_id} not found"}, status=404)
        except Exception as e:
            print(f"Error getting solvent: {str(e)}")
            return JsonResponse({"error": f"Error getting solvent: {str(e)}"}, status=500)
        
        print("3. Running simulation...")
        try:
            # First try the multi_solute_extraction_curve if available
            temperature_k = temperature + 273.15  # Convert to Kelvin
            pressure_bar = pressure
            solvent_volume_l = solvent_volume
            duration_min = duration
            time_step_min = time_step
            
            # Run the extraction simulation
            results = multi_solute_extraction_curve(
                plant_material=plant_material,
                solvent=solvent,
                solvent_volume_l=solvent_volume_l,
                temperature_k=temperature_k,
                pressure_bar=pressure_bar,
                duration_min=duration_min,
                time_step_min=time_step_min
            )
            
            print(f"   Simulation complete")
        except Exception as e:
            print(f"Error running simulation: {str(e)}")
            print(traceback.format_exc())
            return JsonResponse({"error": f"Error running simulation: {str(e)}"}, status=500)
        
        print("4. Creating SimulationRun...")
        try:
            run = SimulationRun.objects.create(
                plant_material=plant_material,
                solvent=solvent,
                solvent_volume=solvent_volume,
                temperature=temperature,
                pressure=pressure,
                duration=duration,
                time_step=time_step
            )
            print(f"   Created run id={run.id}")
            
            # Create visualization record
            if results.get('time_points') and results.get('mass_extracted_g'):
                time_points = results.get('time_points', [])
                mass_curve = results.get('mass_extracted_g', [])
                efficiency_curve = results.get('efficiency_pct', [])
                
                # Create visualization with correct fields
                visualization = SimulationVisualization.objects.create(
                    run=run,
                    sankey_nodes=json.dumps([]),
                    sankey_links=json.dumps([]),
                    process_flow_nodes=json.dumps([]),
                    process_flow_edges=json.dumps([])
                )
                
                # Update the visualization with time series data
                visualization.time_points = json.dumps(time_points)
                visualization.mass_curve = json.dumps(mass_curve)
                visualization.efficiency_curve = json.dumps(efficiency_curve)
                visualization.save()
                
                print(f"   Created visualization id={visualization.id}")
            
            # Process solutes and create extraction results
            for solute_data in solutes_data:
                solute_id = solute_data.get('id')
                concentration = solute_data.get('concentration', 0)
                
                solute = Compound.objects.get(id=solute_id)
                print(f"Found solute: {solute.name}")
                
                # Create the SimulationRunCompound record
                SimulationRunCompound.objects.create(
                    run=run,
                    compound=solute,
                    concentration_pct=concentration
                )
                
                # Create extraction result if we have results
                if results.get('mass_extracted_g') and len(results.get('mass_extracted_g')) > 0:
                    extracted_mass = results.get('mass_extracted_g')[-1]
                    efficiency = results.get('efficiency_pct', [0])[-1] if results.get('efficiency_pct') else 0
                    
                    # Create with correct field names from models.py
                    CompoundExtractionResult.objects.create(
                        run=run,
                        compound=solute,
                        initial_concentration_pct=concentration,
                        extracted_mass_g=extracted_mass,
                        extraction_efficiency_pct=efficiency,
                        final_concentration_pct=concentration * efficiency / 100,
                        time_points=json.dumps(results.get('time_points', [])),
                        mass_curve=json.dumps(results.get('mass_extracted_g', [])),
                        efficiency_curve=json.dumps(results.get('efficiency_pct', []))
                    )
                    
                    print(f"   Created extraction result for {solute.name}")
            
            # Create time series records for detailed analysis
            if results.get('time_points') and results.get('mass_extracted_g'):
                time_points = results.get('time_points', [])
                mass_curve = results.get('mass_extracted_g', [])
                efficiency_curve = results.get('efficiency_pct', [])
                concentration_curve = results.get('concentration_g_l', [])
                
                # Create time series records for each time point
                for i, time_point in enumerate(time_points):
                    if i < len(mass_curve) and i < len(efficiency_curve):
                        SimulationTimeSeries.objects.create(
                            run=run,
                            time_min=time_point,
                            mass_extracted_g=mass_curve[i],
                            predicted_yield_g=mass_curve[i],
                            concentration_g_per_l=concentration_curve[i] if i < len(concentration_curve) else 0,
                            max_theoretical_yield_g=plant_material.mass * plant_material.cannabinoid_percentage,
                            extraction_efficiency_pct=efficiency_curve[i],
                            mass_transfer_coefficient=results.get('k_eff'),
                            solubility_limit_g_l=results.get('solubility_limit')
                        )
            
            
            # Calculate raffinate mass
            plant_mass = plant_material.mass
            extracted_mass = results.get('mass_extracted_g', [])[-1] if results.get('mass_extracted_g') and len(results.get('mass_extracted_g')) > 0 else 0
            raffinate_mass = plant_mass - extracted_mass
            raffinate_percentage = (raffinate_mass / plant_mass) * 100 if plant_mass > 0 else 0
            
            # Prepare response data
            response_data = {
                'simulation_run_id': run.id,
                'results': {
                    'time_series': [
                        {
                            'time': time_points[i],
                            'mass_extracted': mass_curve[i] if i < len(mass_curve) else 0,
                            'efficiency': efficiency_curve[i] if i < len(efficiency_curve) else 0
                        } for i in range(len(time_points))
                    ],
                    'cannabinoid_yield': extracted_mass,
                    'cannabinoid_percentage': efficiency_curve[-1] if efficiency_curve else 0,
                    'terpene_yield': 0,  # We don't track terpenes yet
                    'terpene_percentage': 0,
                    'raffinate_mass': raffinate_mass,
                    'raffinate_percentage': raffinate_percentage
                }
            }
            
            print(f"   Simulation complete")
            print(f"DEBUG - Response data: raffinate_mass={response_data['results']['raffinate_mass']}, raffinate_percentage={response_data['results']['raffinate_percentage']}")
            return JsonResponse(response_data)
            
        except Exception as e:
            print(f"Error in run_extraction: {str(e)}")
            print(traceback.format_exc())  # Print the full traceback
            return JsonResponse({"error": str(e)}, status=500)
        
    except Exception as e:
        import traceback
        print("Error in run_extraction:", str(e))
        print(traceback.format_exc())
        return JsonResponse({"error": str(e)}, status=500)

@api_view(['GET'])
def get_simulation_results(request, run_id):
    try:
        simulation_run = SimulationRun.objects.get(id=run_id)
        plant_material = simulation_run.plant_material
        
        # Get the visualization record
        try:
            visualization = SimulationVisualization.objects.filter(run=simulation_run).first()
        except Exception as e:
            print(f"Error getting visualization: {str(e)}")
            visualization = None
        
        # Get the extraction results
        try:
            extraction_results = CompoundExtractionResult.objects.filter(run=simulation_run)
        except Exception as e:
            print(f"Error getting extraction results: {str(e)}")
            extraction_results = []
        
        # Calculate total yields and percentages
        cannabinoid_yield = 0
        terpene_yield = 0
        
        for result in extraction_results:
            if result.compound.chemical_class == 'cannabinoid':
                cannabinoid_yield += result.extracted_mass_g
            elif result.compound.chemical_class == 'terpene':
                terpene_yield += result.extracted_mass_g
        
        # Calculate percentages based on plant material
        total_cannabinoid_content = plant_material.mass * plant_material.cannabinoid_percentage
        
        # Avoid division by zero
        cannabinoid_percentage = (cannabinoid_yield / total_cannabinoid_content * 100) if total_cannabinoid_content > 0 else 0
        
        # Get time series data from the visualization record
        time_series = []
        if visualization:
            try:
                # Handle the case where these fields might be missing
                time_points = json.loads(visualization.time_points) if hasattr(visualization, 'time_points') and visualization.time_points else []
                mass_curve = json.loads(visualization.mass_curve) if hasattr(visualization, 'mass_curve') and visualization.mass_curve else []
                efficiency_curve = json.loads(visualization.efficiency_curve) if hasattr(visualization, 'efficiency_curve') and visualization.efficiency_curve else []
                
                for i in range(len(time_points)):
                    time_series.append({
                        'time': time_points[i],
                        'mass': mass_curve[i] if i < len(mass_curve) else 0,
                        'efficiency': efficiency_curve[i] if i < len(efficiency_curve) else 0
                    })
            except Exception as e:
                print(f"Error processing visualization data: {str(e)}")
        
        # Calculate raffinate (unextracted material)
        raffinate_mass = plant_material.mass - cannabinoid_yield - terpene_yield
        raffinate_percentage = (raffinate_mass / plant_material.mass) * 100
        
        # Store this in the SimulationAggregateResult if it doesn't exist
        try:
            agg_result = SimulationAggregateResult.objects.get(run=simulation_run)
            if not agg_result.raffinate_yield_g:
                agg_result.raffinate_yield_g = raffinate_mass
                agg_result.raffinate_percentage = raffinate_percentage
                agg_result.save()
        except SimulationAggregateResult.DoesNotExist:
            # Create the aggregate result if it doesn't exist
            SimulationAggregateResult.objects.create(
                run=simulation_run,
                cannabinoid_yield_g=cannabinoid_yield,
                cannabinoid_percentage=cannabinoid_percentage,
                terpene_yield_g=terpene_yield,
                terpene_percentage=0,
                raffinate_yield_g=raffinate_mass,
                raffinate_percentage=raffinate_percentage,
                total_input_mass_g=plant_material.mass,
                total_extracted_mass_g=cannabinoid_yield + terpene_yield,
                overall_efficiency_pct=cannabinoid_percentage
            )
        
        # Format the response
        response_data = {
            'parameters': {
                'temperature': simulation_run.temperature,
                'pressure': simulation_run.pressure,
                'particle_size': plant_material.particle_size,
                'bed_porosity': plant_material.bed_porosity,
                'effective_diffusivity': plant_material.effective_diffusivity,
                'solvent_volume': simulation_run.solvent_volume,
                'duration': simulation_run.duration
            },
            'results': {
                'time_series': time_series,
                'cannabinoid_yield': cannabinoid_yield,
                'cannabinoid_percentage': cannabinoid_percentage,
                'terpene_yield': terpene_yield,
                'terpene_percentage': 0,  # We don't track terpene percentage yet
                'raffinate_mass': raffinate_mass,
                'raffinate_percentage': raffinate_percentage
            },
            'visualizations': {
                'mass_flow': {
                    'nodes': [
                        {'id': 'input', 'label': 'Plant Material', 'value': plant_material.mass},
                        {'id': 'cannabinoids', 'label': 'Cannabinoids', 'value': cannabinoid_yield},
                        {'id': 'terpenes', 'label': 'Terpenes', 'value': terpene_yield},
                        {'id': 'raffinate', 'label': 'Raffinate', 'value': raffinate_mass}
                    ],
                    'links': [
                        {'source': 'input', 'target': 'cannabinoids', 'value': cannabinoid_yield},
                        {'source': 'input', 'target': 'terpenes', 'value': terpene_yield},
                        {'source': 'input', 'target': 'raffinate', 'value': raffinate_mass}
                    ]
                },
                'process_flow': {}  # To be implemented
            }
        }
        
        print(f"DEBUG - Response data: raffinate_mass={response_data['results']['raffinate_mass']}, raffinate_percentage={response_data['results']['raffinate_percentage']}")
        return JsonResponse(response_data)
    
    except SimulationRun.DoesNotExist:
        return JsonResponse({'error': 'Simulation run not found'}, status=404)
    except Exception as e:
        import traceback
        print(f"Error in get_simulation_results: {str(e)}")
        print(traceback.format_exc())
        return JsonResponse({'error': str(e)}, status=500)

@api_view(['GET'])
def get_aggregated_results(request, run_id):
    try:
        agg_results = SimulationAggregateResult.objects.get(run_id=run_id)
        serializer = SimulationAggregateResultSerializer(agg_results)
        return JsonResponse({"aggregated_results": serializer.data})
    except SimulationAggregateResult.DoesNotExist:
        return JsonResponse({"error": "No aggregated results found"}, status=404)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@api_view(['GET'])
def get_extraction_performance(request, run_id):
    try:
        results = CompoundExtractionResult.objects.filter(
            run_id=run_id
        ).select_related('compound')
        
        performance_data = {
            'compounds': [
                {
                    'name': result.compound.name,
                    'chemical_class': result.compound.chemical_class,
                    'extraction_curve': {
                        'time': list(range(0, int(result.run.duration))),
                        'mass_extracted': [result.extracted_mass_g],
                        'efficiency': [result.extraction_efficiency_pct]
                    }
                } for result in results
            ]
        }
        
        return JsonResponse({'performance_data': performance_data})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@api_view(['GET'])
def get_sankey_diagram(request, run_id):
    print(f"\nHandling Sankey request for run_id: {run_id}")
    try:
        visualization = SimulationVisualization.objects.get(run_id=run_id)
        response = JsonResponse({
            'sankey_data': {
                'nodes': visualization.sankey_nodes,
                'links': visualization.sankey_links
            }
        })
        response["Content-Type"] = "application/json"
        response["Access-Control-Allow-Origin"] = "*"
        return response
    except SimulationVisualization.DoesNotExist:
        return JsonResponse(
            {"error": "Visualization not found"}, 
            status=404,
            content_type="application/json"
        )

@api_view(['GET'])
def get_process_flow_diagram(request, run_id):
    try:
        visualization = SimulationVisualization.objects.get(run_id=run_id)
        print("Raw process flow data:")
        print("Nodes:", type(visualization.process_flow_nodes), visualization.process_flow_nodes)
        print("Edges:", type(visualization.process_flow_edges), visualization.process_flow_edges)
        
        # Ensure we're returning valid JSON structure
        return JsonResponse({
            'process_flow': {
                'nodes': visualization.process_flow_nodes.get('nodes', []),
                'edges': visualization.process_flow_edges.get('edges', [])
            }
        }, json_dumps_params={'indent': 2})  # Pretty print for debugging
    except SimulationVisualization.DoesNotExist:
        return JsonResponse({"error": "Process flow data not found"}, status=404)
    except Exception as e:
        print(f"Error serializing process flow: {str(e)}")
        return JsonResponse({"error": str(e)}, status=500)

@api_view(['GET'])
def get_compound_thermodynamics(request, run_id):
    try:
        results = CompoundExtractionResult.objects.filter(
            run_id=run_id
        ).select_related('compound')
        
        thermo_data = [
            {
                'compound_name': result.compound.name,
                'chemical_class': result.compound.chemical_class,
                'properties': {
                    'saturation_pressure': None,  # Placeholder for now
                    'solubility': result.final_concentration_pct,
                    'diffusivity': result.run.plant_material.effective_diffusivity,
                    'mass_transfer_coeff': 0.3  # Placeholder
                }
            } for result in results
        ] if results else []
        
        return JsonResponse({'thermodynamic_data': thermo_data})
    except Exception as e:
        print(f"Error in get_compound_thermodynamics: {str(e)}")  # Add debug print
        return JsonResponse({"error": str(e)}, status=500)

@api_view(['GET'])
def get_operating_parameters(request, run_id):
    try:
        run = SimulationRun.objects.get(id=run_id)
        # Don't require aggregate results since they're now nullable
        agg_results = SimulationAggregateResult.objects.filter(run=run).first()
        
        parameters_data = {
            'operating_conditions': {
                'temperature': run.temperature,
                'pressure': run.pressure,
                'solvent_volume': run.solvent_volume,
                'duration': run.duration
            },
            'material_properties': {
                'particle_size': getattr(run.plant_material, 'particle_size', 0),
                'bed_porosity': getattr(run.plant_material, 'bed_porosity', 0),
                'effective_diffusivity': getattr(run.plant_material, 'effective_diffusivity', 0)
            },
            'performance_metrics': {
                'overall_efficiency': agg_results.overall_efficiency_pct if agg_results else None,
                'solvent_usage': run.solvent_volume,
                'process_duration': run.duration
            }
        }
        
        return JsonResponse({'parameters_data': parameters_data})
    except SimulationRun.DoesNotExist:
        return JsonResponse({"error": "Simulation run not found"}, status=404)
    except Exception as e:
        print(f"Error in get_operating_parameters: {str(e)}")  # Add debug print
        return JsonResponse({"error": str(e)}, status=500)

@api_view(['GET'])
def get_heatmap(request, run_id):
    try:
        run = SimulationRun.objects.get(id=run_id)
        compound_results = CompoundExtractionResult.objects.filter(
            run=run
        ).select_related('compound')
        
        # Create heatmap data structure
        heatmap_data = {
            'x': list(range(0, int(run.duration))),  # Time points
            'y': [result.compound.name for result in compound_results],  # Compounds
            'z': [
                [result.extraction_efficiency_pct] * int(run.duration)
                for result in compound_results
            ],  # Efficiency values
            'type': 'heatmap',
            'colorscale': 'Viridis'
        }
        
        return JsonResponse({'heatmap_data': heatmap_data})
    except SimulationRun.DoesNotExist:
        return JsonResponse({"error": "Simulation run not found"}, status=404)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@api_view(['GET'])
def test_endpoint(request):
    return JsonResponse({"message": "Test endpoint working"})
