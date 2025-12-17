from rest_framework import serializers
from .models import (
    SimulationRun,
    SimulationRunCompound,
    CompoundExtractionResult,
    SimulationAggregateResult,
    SimulationVisualization,
    Compound,
    PlantMaterial
)
from django.http import JsonResponse
from rest_framework.decorators import api_view

class CompoundSerializer(serializers.ModelSerializer):
    class Meta:
        model = Compound
        fields = [
            'id', 'name', 'compound_type', 'chemical_class'
        ]

class PlantMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlantMaterial
        fields = [
            'strain', 'mass', 'particle_size', 'bed_porosity', 
            'effective_diffusivity', 'cannabinoid_percentage',
            'fat_wax_percentage', 'cellulose_raffinate_percentage',
            'chlorophyll_percentage'
        ]

class SimulationRunCompoundSerializer(serializers.ModelSerializer):
    compound = CompoundSerializer()
    
    class Meta:
        model = SimulationRunCompound
        fields = ['compound', 'concentration_pct']

class CompoundExtractionResultSerializer(serializers.ModelSerializer):
    compound = CompoundSerializer()
    
    class Meta:
        model = CompoundExtractionResult
        fields = [
            'compound',
            'initial_concentration_pct',
            'extracted_mass_g',
            'extraction_efficiency_pct',
            'final_concentration_pct',
            'mass_curve',
            'efficiency_curve',
            'time_points'
        ]

class SimulationRunSerializer(serializers.ModelSerializer):
    plant_material = PlantMaterialSerializer()
    solvent = CompoundSerializer()
    compounds = SimulationRunCompoundSerializer(many=True)
    compound_extraction_results = CompoundExtractionResultSerializer(many=True)
    
    class Meta:
        model = SimulationRun
        fields = [
            'id',
            'plant_material',
            'solvent',
            'solvent_volume',
            'temperature',
            'pressure',
            'duration',
            'time_step',
            'created_at',
            'compounds',
            'compound_extraction_results'
        ]

class SimulationAggregateResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = SimulationAggregateResult
        fields = [
            'cannabinoid_yield_g',
            'cannabinoid_percentage',
            'terpene_yield_g',
            'terpene_percentage',
            'raffinate_yield_g',
            'raffinate_percentage',
            'total_input_mass_g',
            'total_extracted_mass_g',
            'overall_efficiency_pct'
        ]

class SimulationVisualizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SimulationVisualization
        fields = [
            'sankey_nodes',
            'sankey_links',
            'process_flow_nodes',
            'process_flow_edges'
        ]

@api_view(['POST'])
def run_extraction(request):
    data = request.data
    results = perform_extraction_logic(data)
    return JsonResponse({"results": results})

def perform_extraction_logic(data):
    # Implement your extraction logic here
    return [{"time": 0, "concentration": 0}]  # Example response 