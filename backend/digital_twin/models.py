from django.db import models
from django.db.models import Avg
import json

# -----------------------------------------------------------------------------
# Plant Material Model
# -----------------------------------------------------------------------------

class PlantMaterial(models.Model):
    """
    Represents the plant material (e.g., cannabis biomass).
    Stores mass and various chemical content percentages.
    """
    strain = models.CharField(max_length=100)
    particle_size = models.FloatField(
        help_text="Size of the plant material particles in mm"
    )
    bed_porosity = models.FloatField(
        help_text="Porosity of the bed of plant material in %"
    )
    effective_diffusivity = models.FloatField(
        help_text="Effective diffusivity of the plant material in m²/s"
    )
    mass = models.FloatField(help_text="Mass of plant material in grams")
    
    # Legacy percentage fields - kept for backward compatibility
    cannabinoid_percentage = models.FloatField(
        help_text="Fraction or percentage of cannabinoids in the plant material, e.g. 0.15 for 15%"
    )
    fat_wax_percentage = models.FloatField(
        null=True,
        blank=True,
        help_text="Fraction or percentage of fat/wax content in the plant material"
    )
    cellulose_raffinate_percentage = models.FloatField(
        null=True,
        blank=True,
        help_text="Fraction or percentage of cellulose/raffinate content in the plant material"
    )
    chlorophyll_percentage = models.FloatField(
        null=True,
        blank=True,
        help_text="Fraction or percentage of chlorophyll content in the plant material"
    )
    terpene_percentage = models.FloatField(
        null=True,
        blank=True,
        help_text="Fraction or percentage of terpene content in the plant material"
    )
    
    # New relationship with compounds - allows for precise specification of each compound in the material
    compounds = models.ManyToManyField(
        'Compound',
        through='PlantMaterialCompound',
        related_name='plant_materials',
        help_text="Specific compounds present in this plant material with their concentrations"
    )
    
    def __str__(self):
        return f"{self.strain} ({self.mass}g)"


# -----------------------------------------------------------------------------
# Compound + Physical Properties
# -----------------------------------------------------------------------------

class Compound(models.Model):
    """Represents a chemical compound (solvent or solute)"""
    COMPOUND_TYPE = [
        ('solvent', 'Solvent'),
        ('solute', 'Solute')
    ]
    
    CHEMICAL_CLASS = [
        ('cannabinoid', 'Cannabinoid'),
        ('terpene', 'Terpene'),
        ('chlorophyll', 'Chlorophyll'),
        ('fat/wax', 'Fat/Wax'),
        ('other', 'Other'),
        ('cellulose/raffinate', 'Cellulose/Raffinate')
    ]
    
    name = models.CharField(max_length=100)
    compound_type = models.CharField(max_length=10, choices=COMPOUND_TYPE)
    chemical_class = models.CharField(
        max_length=20, 
        choices=CHEMICAL_CLASS,
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.name} ({self.compound_type})"


class CompoundPhysicalProperty(models.Model):
    """
    Stores general physical properties for any compound.
    For instance: boiling point, molecular weight, vapor pressure, etc.
    """
    compound = models.ForeignKey(Compound, on_delete=models.CASCADE)
    property_name = models.CharField(
        max_length=100, 
        help_text="Name or descriptor, e.g., Boiling Point, Vapor Pressure, etc."
    )
    value = models.FloatField()
    unit = models.CharField(max_length=50, help_text="Units of the property (e.g., K, bar, g/mol)")
    temperature = models.FloatField(
        null=True, 
        blank=True,
        help_text="Temperature at which this property applies, if relevant (°C or K)."
    )
    source = models.CharField(
        max_length=100, 
        null=True, 
        blank=True,
        help_text="Optional reference or literature source for this property."
    )

    def __str__(self):
        return f"{self.compound.name} - {self.property_name}: {self.value} {self.unit}"


# -----------------------------------------------------------------------------
# Simulation Run Models
# -----------------------------------------------------------------------------

class SimulationRun(models.Model):  # Renamed from SimulationRun_Inputs
    """
    Stores the primary input parameters for a simulation run.
    """
    plant_material = models.ForeignKey(PlantMaterial, on_delete=models.CASCADE)
    solvent = models.ForeignKey(Compound, on_delete=models.CASCADE)
    solvent_volume = models.FloatField()
    temperature = models.FloatField()
    pressure = models.FloatField()
    duration = models.FloatField()
    time_step = models.FloatField(default=0.5)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Run {self.id} - {self.created_at}"


# -----------------------------------------------------------------------------
# Thermodynamic Calculation Models
# -----------------------------------------------------------------------------

class ThermoCalculationRecord(models.Model):
    """
    Stores the results of thermodynamic calculations for a given
    simulation run and compound at a specified temperature and pressure.
    """
    simulation_run = models.ForeignKey(
        SimulationRun,
        on_delete=models.CASCADE,
        related_name='thermo_calculations'
    )
    compound = models.ForeignKey(
        Compound,
        on_delete=models.CASCADE
    )
    temperature_k = models.FloatField()
    pressure_bar = models.FloatField()
    saturation_pressure_bar = models.FloatField(
        null=True, blank=True,
        help_text="Calculated saturation pressure from Peng-Robinson EoS"
    )
    mass_transfer_coefficient = models.FloatField(
        null=True, blank=True,
        help_text="Calculated mass transfer coefficient (m/s)"
    )
    effective_diffusivity = models.FloatField(
        null=True, blank=True,
        help_text="Calculated effective diffusivity (m²/s)"
    )
    solute_properties = models.TextField(
        help_text="JSON serialized solute properties"
    )
    solvent_properties = models.TextField(
        help_text="JSON serialized solvent properties"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"ThermoCalc (Run {self.simulation_run_id}, Compound {self.compound_id}, T={self.temperature_k}K)"

    def update_from_calculation_results(self, results):
        """
        Update record with externally calculated thermodynamic results
        
        Args:
            results: Dictionary with calculation results including:
                   - saturation_pressure_bar
                   - mass_transfer_coefficient
                   - effective_diffusivity
                   - solute_properties (dict to be JSON serialized)
                   - solvent_properties (dict to be JSON serialized)
        """
        # Store the properties used
        if 'solute_properties' in results:
            self.solute_properties = json.dumps(results['solute_properties'])
        
        if 'solvent_properties' in results:
            self.solvent_properties = json.dumps(results['solvent_properties'])
        
        # Update calculated values
        if 'saturation_pressure_bar' in results:
            self.saturation_pressure_bar = results['saturation_pressure_bar']
            
        if 'mass_transfer_coefficient' in results:
            self.mass_transfer_coefficient = results['mass_transfer_coefficient']
            
        if 'effective_diffusivity' in results:
            self.effective_diffusivity = results['effective_diffusivity']
            
        self.save()


class SimulationRunCompound(models.Model):
    """
    Links compounds to simulation runs with their initial concentrations.
    """
    run = models.ForeignKey(
        SimulationRun, 
        on_delete=models.CASCADE,
        related_name='compounds'
    )
    compound = models.ForeignKey(Compound, on_delete=models.CASCADE)
    # Check the actual field name here
    concentration_pct = models.FloatField(default=0.0, help_text="Concentration in percentage")
    
    class Meta:
        unique_together = ('run', 'compound')
    
    def __str__(self):
        return f"{self.compound.name} in Run #{self.run.id}"


class SimulationTimeSeries(models.Model):  # Renamed from SimulationRun_Result
    """
    Stores time-step results for each extraction simulation run
    (e.g., mass extracted, concentration, etc.).
    """
    run = models.ForeignKey(
        SimulationRun, 
        on_delete=models.CASCADE,
        related_name='time_series'
    )

    # Key extraction metrics at this time step
    time_min = models.FloatField(help_text="Time point (minutes)")
    mass_extracted_g = models.FloatField(help_text="Cumulative mass extracted (g)")
    concentration_g_per_l = models.FloatField(help_text="Concentration in solvent (g/L)")

    # Additional parameters
    max_theoretical_yield_g = models.FloatField(
        help_text="Maximum theoretical yield (g) based on input concentration"
    )
    predicted_yield_g = models.FloatField(
        help_text="Predicted yield (g) from simulation"
    )
    extraction_efficiency_pct = models.FloatField(
        help_text="(Predicted yield / theoretical max yield) * 100",
        null=True,
        blank=True
    )

    mass_transfer_coefficient = models.FloatField(
        help_text="Mass transfer coefficient (m/s)",
        null=True
    )
    effective_diffusivity = models.FloatField(
        help_text="Effective diffusivity (m²/s)",
        null=True
    )
    solubility_limit_g_l = models.FloatField(
        help_text="Solubility limit (g/L)",
        null=True
    )
    particle_mass_g = models.FloatField(
        help_text="Mass of one particle (g)",
        null=True
    )
    particle_volume_m3 = models.FloatField(
        help_text="Volume of one particle (m³)",
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['run', 'time_min']

    def __str__(self):
        return f"Time Series (Run {self.run.id}) - t={self.time_min}min"

    def calculate_max_theoretical_yield(self):
        """
        Calculates maximum theoretical yield based on aggregated solute concentrations.
        """
        total_concentration = sum(
            rc.concentration_pct for rc in self.run.compounds.all()
        )
        return self.run.plant_material.mass * (total_concentration / 100.0)

    def save(self, *args, **kwargs):
        if not self.max_theoretical_yield_g:
            self.max_theoretical_yield_g = self.calculate_max_theoretical_yield()

        if self.max_theoretical_yield_g > 0:
            self.extraction_efficiency_pct = (
                self.predicted_yield_g / self.max_theoretical_yield_g
            ) * 100.0

        super().save(*args, **kwargs)


class SimulationAggregateResult(models.Model):  # Renamed from SimulationRun_Agg_Results
    """
    Stores aggregated results by chemical class for each run (one-to-one).
    """
    run = models.OneToOneField(
        SimulationRun, 
        on_delete=models.CASCADE,
        related_name='aggregate_result'
    )
    cannabinoid_yield_g = models.FloatField(null=True, blank=True)
    cannabinoid_percentage = models.FloatField(null=True, blank=True)
    terpene_yield_g = models.FloatField(null=True, blank=True)
    terpene_percentage = models.FloatField(null=True, blank=True)
    raffinate_yield_g = models.FloatField(null=True, blank=True)
    raffinate_percentage = models.FloatField(null=True, blank=True)
    total_input_mass_g = models.FloatField(null=True, blank=True)
    total_extracted_mass_g = models.FloatField(null=True, blank=True)
    overall_efficiency_pct = models.FloatField(null=True, blank=True)

    def __str__(self):
        return f"Aggregate Results - Run {self.run.id}"


class SimulationVisualization(models.Model):
    """
    Stores visualization data (e.g., Sankey or flow diagrams) for each run.
    """
    run = models.OneToOneField(
        SimulationRun, 
        on_delete=models.CASCADE,
        related_name='visualization'
    )
    sankey_nodes = models.JSONField()
    sankey_links = models.JSONField()
    process_flow_nodes = models.JSONField()
    process_flow_edges = models.JSONField()

    def save(self, *args, **kwargs):
        # Optional: ensure data is valid JSON if you get it as strings
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Visualization for Run {self.run.id}"


class CompoundExtractionResult(models.Model):
    """
    Stores per-compound extraction results for each run:
    initial concentration, final concentration, time-series data, etc.
    """
    run = models.ForeignKey(
        SimulationRun,
        on_delete=models.CASCADE,
        related_name='compound_extraction_results'
    )
    compound = models.ForeignKey(Compound, on_delete=models.CASCADE)
    initial_concentration_pct = models.FloatField()
    extracted_mass_g = models.FloatField()
    extraction_efficiency_pct = models.FloatField()
    final_concentration_pct = models.FloatField()

    # Store time series in JSON (or in a separate time-step table if you prefer)
    mass_curve = models.TextField(null=True, blank=True)
    efficiency_curve = models.TextField(null=True, blank=True)
    time_points = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"{self.compound.name} - Run {self.run.id}"

    def get_mass_curve(self):
        return json.loads(self.mass_curve) if self.mass_curve else []
        
    def get_efficiency_curve(self):
        return json.loads(self.efficiency_curve) if self.efficiency_curve else []
        
    def get_time_points(self):
        return json.loads(self.time_points) if self.time_points else []

class PlantMaterialCompound(models.Model):
    """
    Through model for the many-to-many relationship between PlantMaterial and Compound.
    Stores the concentration of each compound in the plant material.
    """
    plant_material = models.ForeignKey('PlantMaterial', on_delete=models.CASCADE)
    compound = models.ForeignKey('Compound', on_delete=models.CASCADE)
    concentration_pct = models.FloatField(
        help_text="Concentration percentage of the compound in the plant material"
    )
    
    class Meta:
        unique_together = ('plant_material', 'compound')
        verbose_name = "Plant Material Compound"
        verbose_name_plural = "Plant Material Compounds"
    
    def __str__(self):
        return f"{self.plant_material.strain} - {self.compound.name} ({self.concentration_pct}%)"