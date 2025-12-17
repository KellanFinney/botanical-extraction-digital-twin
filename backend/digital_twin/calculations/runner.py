from typing import Dict, List, Optional
from .thermo_calcs import (
    get_compound_props,
    calculate_mass_transfer_coefficient,
    calculate_effective_diffusivity,
    compute_solubility_limit_eos
)
from .extraction_model import multi_solute_extraction_curve
import json

class SimulationRunner:
    def __init__(self, plant_material, solvent):
        self.plant_material = plant_material
        self.solvent = solvent
        self.thermo_params = {}

    def precompute_thermodynamic_parameters(
        self,
        temperature_k: float,
        pressure_bar: float
    ) -> Dict:
        """
        Precompute thermodynamic parameters required for the simulation.
        Uses centralized compound properties for consistent calculations.
        
        Args:
            temperature_k: System temperature in Kelvin
            pressure_bar: System pressure in bar
            
        Returns:
            Dictionary of precomputed parameters
        """
        from .extraction_model import precompute_extraction_params
        
        # Get precomputed extraction parameters
        params = precompute_extraction_params(
            plant_material=self.plant_material,
            solvent=self.solvent,
            temperature_k=temperature_k,
            pressure_bar=pressure_bar
        )
        
        return params

    def run_simulation(
        self,
        solvent_volume_l: float,
        temperature_k: float,
        pressure_bar: float,
        duration_min: float,
        time_step_min: float
    ) -> Dict:
        """
        Run the extraction simulation with the given parameters.
        
        Args:
            solvent_volume_l: Volume of solvent in liters
            temperature_k: System temperature in Kelvin
            pressure_bar: System pressure in bar
            duration_min: Total extraction time in minutes
            time_step_min: Time step for simulation in minutes
            
        Returns:
            Dictionary containing simulation results
        """
        from .extraction_model import multi_solute_extraction_curve
        
        # Run the extraction simulation using our multi-solute model
        results = multi_solute_extraction_curve(
            plant_material=self.plant_material,
            solvent=self.solvent,
            solvent_volume_l=solvent_volume_l,
            temperature_k=temperature_k,
            pressure_bar=pressure_bar,
            duration_min=duration_min,
            time_step_min=time_step_min
        )
        
        return results

def run_extraction_simulation(
    plant_material,
    solvent,
    solvent_volume_l,
    temperature_k,
    pressure_bar,
    duration_min,
    time_step_min
):
    """
    High-level function to run an extraction simulation.
    Creates a SimulationRunner instance and executes the simulation.
    
    Args:
        plant_material: Plant material object containing strain and composition data
        solvent: Solvent compound object
        solvent_volume_l: Volume of solvent in liters
        temperature_k: System temperature in Kelvin
        pressure_bar: System pressure in bar
        duration_min: Total extraction time in minutes
        time_step_min: Time step for simulation in minutes
        
    Returns:
        Dictionary containing simulation results
    """
    # Create a simulation runner
    runner = SimulationRunner(plant_material, solvent)
    
    # Run the simulation
    results = runner.run_simulation(
        solvent_volume_l=solvent_volume_l,
        temperature_k=temperature_k,
        pressure_bar=pressure_bar,
        duration_min=duration_min,
        time_step_min=time_step_min
    )
    
    return results
