from .models import (
    Compound, 
    CompoundPhysicalProperty, 
    SimulationRunCompound, 
    CompoundExtractionResult, 
    SimulationAggregateResult, 
    SimulationVisualization,
    SimulationRun,
    PlantMaterial
)
from digital_twin.calculations.thermo_calcs import peng_robinson_sat_pressure
from digital_twin.calculations.extraction_model import multi_solute_extraction_curve
import math
import numpy as np
import json

def get_compound_properties(compound_name):
    try:
        compound = Compound.objects.get(name=compound_name)
        properties = CompoundPhysicalProperty.objects.filter(compound=compound)
        
        property_dict = {prop.property_name: {
            "value": prop.value,
            "unit": prop.unit,
            "temperature": prop.temperature,
            "source": prop.source
        } for prop in properties}
        
        return property_dict
    except Compound.DoesNotExist:
        return {"error": f"Compound '{compound_name}' not found."}

def calculate_saturation_pressure(T, Tc, Pc, omega):
    try:
        Psat = peng_robinson_sat_pressure(T, Tc, Pc, omega)
        return {"Psat": Psat, "unit": "bar"}
    except RuntimeError as e:
        return {"error": str(e)}

def calculate_solubility(solute, solvent, temperature_k, pressure_bar):
    """
    Calculate solubility limit based on compound properties.
    Uses critical properties and acentric factors to estimate solubility.
    """
    # Basic correlation based on reduced temperature and pressure
    Tr = temperature_k / solute.critical_temperature
    Pr = pressure_bar / solute.critical_pressure
    
    # Simple correlation (you would replace this with your actual model)
    base_solubility = 100.0  # g/L base case
    temp_factor = math.exp(2.0 * (Tr - 0.8))  # increases with temperature
    pressure_factor = math.sqrt(Pr)  # increases with pressure
    
    # Adjust based on solute-solvent interaction (using acentric factors)
    interaction_factor = 1.0 + abs(solute.acentric_factor - solvent.acentric_factor)
    
    solubility = base_solubility * temp_factor * pressure_factor * interaction_factor
    
    return min(solubility, 1e4)  # Cap at reasonable maximum 

def run_extraction_simulation(
    plant_mass,
    cannabinoid_percentage,
    solvent_volume,
    temperature,
    pressure,
    duration,
    time_step,
    particle_size,
    bed_porosity,
    effective_diffusivity
):
    """
    Run a simplified extraction simulation and return the results.
    """
    try:
        # Convert parameters to appropriate units if needed
        plant_mass_g = float(plant_mass)
        cannabinoid_mass_g = plant_mass_g * float(cannabinoid_percentage)
        solvent_volume_l = float(solvent_volume)
        duration_min = float(duration)
        time_step_min = float(time_step)
        
        # Calculate number of time steps
        num_steps = int(duration_min / time_step_min) + 1
        
        # Generate time points
        time_points = [i * time_step_min for i in range(num_steps)]
        
        # Simple extraction model (first-order kinetics)
        # Extraction rate constant (min^-1) - this would depend on many factors
        k = 0.1 * (temperature / 25.0) * (pressure / 1.0) * (1.0 / particle_size) * bed_porosity * effective_diffusivity
        
        # Calculate extraction curve
        extracted_mass = []
        for t in time_points:
            # First-order kinetics: m(t) = m_total * (1 - exp(-k*t))
            mass_at_time_t = cannabinoid_mass_g * (1 - np.exp(-k * t))
            extracted_mass.append(mass_at_time_t)
        
        # Calculate efficiency at each time point
        efficiency = [100 * m / cannabinoid_mass_g for m in extracted_mass]
        
        # Final extracted mass and efficiency
        final_extracted_mass = extracted_mass[-1]
        final_efficiency = efficiency[-1]
        
        # Return results
        return {
            "total_extracted_mass_g": float(final_extracted_mass),
            "aggregate_results": {
                "overall_efficiency_pct": float(final_efficiency)
            },
            "time_series": {
                "time_points_min": time_points,
                "extracted_mass_g": [float(m) for m in extracted_mass],
                "efficiency_pct": [float(e) for e in efficiency]
            }
        }
    except Exception as e:
        print(f"Error in simulation calculation: {str(e)}")
        import traceback
        print(traceback.format_exc())
        raise

def calculate_percentage(value, total):
    """Helper function to calculate percentage safely"""
    if total > 0:
        return (value / total) * 100
    return 0

def create_visualization_data(run_instance, results_by_compound, class_yields):
    """
    Create Sankey diagram and other visualization data
    """
    # Create nodes for Sankey diagram
    nodes = [
        {'name': 'Input Material'},
        {'name': 'Cannabinoids'},
        {'name': 'Terpenes'},
        {'name': 'Raffinate'}
    ]

    # Create links showing mass flows
    links = [
        {
            'source': 0,
            'target': 1,
            'value': class_yields['cannabinoid']['yield']
        },
        {
            'source': 0,
            'target': 2,
            'value': class_yields['terpene']['yield']
        },
        {
            'source': 0,
            'target': 3,
            'value': run_instance.plant_material.mass - (
                class_yields['cannabinoid']['yield'] +
                class_yields['terpene']['yield']
            )
        }
    ]

    SimulationVisualization.objects.create(
        run=run_instance,
        sankey_nodes=nodes,
        sankey_links=links,
        process_flow_nodes={...},  # Add process flow diagram data
        process_flow_edges={...}   # Add process flow connections
    ) 

def store_simulation_results(run_instance, solutes, results_by_compound, initial_masses):
    """Store simulation results in the database"""
    # Calculate aggregated results by chemical class
    class_yields = {
        'cannabinoid': {'yield': 0, 'total': 0},
        'terpene': {'yield': 0, 'total': 0},
        'other': {'yield': 0, 'total': 0}
    }
    
    # Store individual compound results
    for solute in solutes:
        result = results_by_compound[solute.compound.id]
        CompoundExtractionResult.objects.create(
            run=run_instance,
            compound=solute.compound,
            initial_concentration_pct=solute.concentration_pct,
            extracted_mass_g=result['final_mass'],
            extraction_efficiency_pct=result['efficiency'],
            final_concentration_pct=result['final_concentration']
        )
        
        # Aggregate by chemical class
        chem_class = solute.compound.chemical_class
        class_yields[chem_class]['yield'] += result['final_mass']
        class_yields[chem_class]['total'] += initial_masses[solute.compound.id]

    # Create aggregated results
    total_extracted = sum(c['yield'] for c in class_yields.values())
    total_input_mass = run_instance.plant_material.mass
    
    SimulationAggregateResult.objects.create(
        run=run_instance,
        cannabinoid_yield_g=class_yields['cannabinoid']['yield'],
        cannabinoid_percentage=(class_yields['cannabinoid']['yield'] / 
                            class_yields['cannabinoid']['total'] * 100 if class_yields['cannabinoid']['total'] > 0 else 0),
        terpene_yield_g=class_yields['terpene']['yield'],
        terpene_percentage=(class_yields['terpene']['yield'] / 
                        class_yields['terpene']['total'] * 100 if class_yields['terpene']['total'] > 0 else 0),
        raffinate_yield_g=total_input_mass - total_extracted,
        raffinate_percentage=((total_input_mass - total_extracted) / total_input_mass * 100),
        total_input_mass_g=total_input_mass,
        total_extracted_mass_g=total_extracted,
        overall_efficiency_pct=(total_extracted / total_input_mass * 100)
    )
    
    # Create visualization data
    create_visualization_data(run_instance, results_by_compound, class_yields)

def format_simulation_response(run_instance, results_by_compound):
    """Format simulation results for API response"""
    return {
        'run_id': run_instance.id,
        'results': results_by_compound,
        'message': 'Simulation completed successfully'
    } 

def run_extraction_simulation_simple(
    plant_mass,
    cannabinoid_percentage,
    solvent_volume,
    temperature,
    pressure,
    duration,
    time_step,
    particle_size,
    bed_porosity,
    effective_diffusivity
):
    """
    A simplified version of the extraction simulation for testing.
    """
    try:
        # Basic calculation without complex math
        plant_mass_g = float(plant_mass)
        cannabinoid_mass_g = plant_mass_g * float(cannabinoid_percentage)
        
        # Simple efficiency calculation (50% extraction)
        extracted_mass = cannabinoid_mass_g * 0.5
        efficiency = 50.0
        
        # Return results
        return {
            "total_extracted_mass_g": float(extracted_mass),
            "aggregate_results": {
                "overall_efficiency_pct": float(efficiency)
            },
            "time_series": {
                "time_points_min": [0, duration/2, duration],
                "extracted_mass_g": [0, extracted_mass/2, extracted_mass],
                "efficiency_pct": [0, efficiency/2, efficiency]
            }
        }
    except Exception as e:
        print(f"Error in simplified simulation: {str(e)}")
        import traceback
        print(traceback.format_exc())
        raise 