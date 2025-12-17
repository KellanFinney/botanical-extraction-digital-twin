from django.contrib import admin
from .models import (
    Compound,
    PlantMaterial,
    PlantMaterialCompound,
    CompoundPhysicalProperty,
    SimulationRun,
    SimulationRunCompound,
    SimulationTimeSeries,
    SimulationAggregateResult,
    SimulationVisualization,
    CompoundExtractionResult
)

class PlantMaterialCompoundInline(admin.TabularInline):
    model = PlantMaterialCompound
    extra = 1
    autocomplete_fields = ['compound']

@admin.register(PlantMaterial)
class PlantMaterialAdmin(admin.ModelAdmin):
    list_display = ('strain', 'mass', 'cannabinoid_percentage', 'get_compounds_display')
    search_fields = ('strain',)
    inlines = [PlantMaterialCompoundInline]
    
    def get_compounds_display(self, obj):
        compounds = PlantMaterialCompound.objects.filter(plant_material=obj)
        if compounds.exists():
            return ", ".join([f"{c.compound.name} ({c.concentration_pct}%)" for c in compounds])
        return "No specific compounds"
    get_compounds_display.short_description = "Compounds"

@admin.register(Compound)
class CompoundAdmin(admin.ModelAdmin):
    list_display = ('name', 'compound_type', 'chemical_class')
    list_filter = ('compound_type', 'chemical_class')
    search_fields = ('name',)

@admin.register(PlantMaterialCompound)
class PlantMaterialCompoundAdmin(admin.ModelAdmin):
    list_display = ('plant_material', 'compound', 'concentration_pct')
    list_filter = ('compound__chemical_class', 'plant_material__strain')
    search_fields = ('plant_material__strain', 'compound__name')
    autocomplete_fields = ['compound', 'plant_material']

# Register other models as needed
admin.site.register(CompoundPhysicalProperty)
admin.site.register(SimulationRun)
admin.site.register(SimulationRunCompound)
admin.site.register(SimulationTimeSeries)
admin.site.register(SimulationAggregateResult)
admin.site.register(SimulationVisualization)
admin.site.register(CompoundExtractionResult) 