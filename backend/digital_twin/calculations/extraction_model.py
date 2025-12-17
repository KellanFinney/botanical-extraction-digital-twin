"""
Extraction Model for Multi-Solute Botanical Extraction

This module implements the extraction simulation engine, including:
- Multi-solute extraction curves
- Two-phase mass transfer kinetics (fast surface + slow diffusion)
- Solubility-limited extraction

All configurable parameters are loaded from the centralized coefficients module.
"""

import math
import numpy as np
from typing import List, Dict, Optional
import scipy.optimize
from .thermo_calcs import (
    calculate_hansen_solubility,
    calculate_mass_transfer_coefficient,
    calculate_effective_diffusivity,
    peng_robinson_sat_pressure,
    compute_solubility_limit_eos,
    get_compound_props,
    get_plant_material_props,
    get_or_calculate_thermo_properties
)
from .compound_properties import COMPOUND_PROPERTIES
from .coefficients import MassTransferParameters as MTP


def precompute_extraction_params(plant_material, solvent, temperature_k, pressure_bar) -> Dict:
    """
    Precompute important extraction parameters such as k_eff and solubility limit.
    """
    # Get solvent properties (this is a compound)
    solvent_props = get_compound_props(solvent)
    
    # For the solute, use centralized cannabinoid properties
    # since plant_material is not a compound
    solute_props = COMPOUND_PROPERTIES.get("generic_cannabinoid")
    
    print(f"  Using cannabinoid properties for extraction: {solute_props}")
    
    thermo_props = get_or_calculate_thermo_properties(
        simulation_run=None,
        compound=None,
        solute_props=solute_props,
        solvent_props=solvent_props
    )
    k_eff = thermo_props['mass_transfer_coefficient']
    
    solubility_limit = compute_solubility_limit_eos(
        solute_props=solute_props,
        temperature_k=temperature_k,
        pressure_bar=pressure_bar
    )
    
    return {
        "k_eff": k_eff,
        "solubility_limit": solubility_limit
    }


def multi_solute_extraction_curve(
    plant_material,
    solvent,
    solvent_volume_l,
    temperature_k,
    pressure_bar,
    duration_min,
    time_step_min
):
    """
    Calculate extraction curves for multiple solutes in the plant material.
    
    Args:
        plant_material: PlantMaterial object containing strain and composition data
        solvent: Solvent compound object
        solvent_volume_l: Volume of solvent in liters
        temperature_k: System temperature in Kelvin
        pressure_bar: System pressure in bar
        duration_min: Total extraction time in minutes
        time_step_min: Time step for simulation in minutes
        
    Returns:
        Dictionary containing simulation results, including per-compound results
    """
    print(f"\n==== Starting multi-solute extraction curve calculation ====")
    print(f"  Plant material: {plant_material.strain}, Mass: {plant_material.mass} g")
    print(f"  Solvent: {solvent.name}")
    print(f"  Solvent volume: {solvent_volume_l} L")
    print(f"  Temperature: {temperature_k} K, Pressure: {pressure_bar} bar")
    print(f"  Duration: {duration_min} min, Time step: {time_step_min} min")
    
    # Get solvent properties
    solvent_props = get_compound_props(solvent)
    print(f"  Solvent properties: {solvent_props}")
    
    # Get all extractable compounds from the plant material
    extractables = get_plant_extractables(plant_material)
    print(f"  Found {len(extractables)} extractable compounds")
    
    # Calculate time points
    time_points = [i * time_step_min for i in range(int(duration_min / time_step_min) + 1)]
    n_points = len(time_points)
    print(f"  Number of time points: {n_points}")
    
    # Initialize results dictionary for each compound
    results_by_compound = {}
    
    # Initialize arrays for total extraction
    total_mass_extracted = [0.0] * n_points
    total_initial_mass = 0.0
    
    # For each extractable compound
    for extractable in extractables:
        compound = extractable["compound"]
        concentration = extractable["concentration"]
        
        # Check if this is a generic compound (string) or an actual Compound object
        is_generic = extractable.get("is_generic", False)
        
        # Get the compound name
        if is_generic:
            compound_name = compound  # Already a string like "generic_cannabinoid"
            # Get properties from our centralized dictionary
            compound_props = COMPOUND_PROPERTIES.get(compound_name)
        else:
            compound_name = compound.name
            # Get compound properties from the database or centralized dictionary
            compound_props = get_compound_props(compound)
        
        print(f"\n  Processing compound: {compound_name}, Concentration: {concentration:.4f}")
        print(f"  Properties: {compound_props}")
        
        # Calculate the initial mass of this compound in the plant material
        initial_mass = plant_material.mass * concentration
        total_initial_mass += initial_mass
        print(f"  Initial mass: {initial_mass:.4f} g")
        
        # Calculate extraction parameters for this specific compound
        thermo_props = get_or_calculate_thermo_properties(
            simulation_run=None,
            compound=compound,
            solute_props=compound_props,
            solvent_props=solvent_props
        )
        k_eff = thermo_props['mass_transfer_coefficient']
        
        solubility_limit = compute_solubility_limit_eos(
            solute_props=compound_props,
            temperature_k=temperature_k,
            pressure_bar=pressure_bar
        )
        
        print(f"  k_eff: {k_eff:.6f} min⁻¹, Solubility limit: {solubility_limit:.4f} g/L")
        
        # Calculate extraction curve for this compound
        mass_extracted, concentration_curve, efficiency = calculate_extraction_curve(
            initial_mass=initial_mass,
            k_eff=k_eff,
            solubility_limit=solubility_limit,
            solvent_volume=solvent_volume_l,
            time_points=time_points
        )
        
        # Store results for this compound
        results_by_compound[compound_name] = {
            "initial_mass_g": initial_mass,
            "mass_extracted_g": mass_extracted,
            "concentration_g_l": concentration_curve,
            "efficiency_pct": efficiency,
            "k_eff": k_eff,
            "solubility_limit": solubility_limit,
            "chemical_class": compound_props.get("chemical_class", "unknown")
        }
        
        # Add to total mass extracted
        for i in range(n_points):
            total_mass_extracted[i] += mass_extracted[i]
    
    # Calculate total concentration and efficiency
    total_concentration = [mass / solvent_volume_l for mass in total_mass_extracted]
    total_efficiency = [100.0 * mass / total_initial_mass if total_initial_mass > 0 else 0.0 
                       for mass in total_mass_extracted]
    
    print(f"\n  Total extraction results:")
    print(f"  Total initial mass: {total_initial_mass:.4f} g")
    print(f"  Final extracted mass: {total_mass_extracted[-1]:.4f} g")
    print(f"  Final concentration: {total_concentration[-1]:.4f} g/L")
    print(f"  Final efficiency: {total_efficiency[-1]:.2f}%")
    
    # Return comprehensive results
    return {
        "time_points": time_points,
        "mass_extracted_g": total_mass_extracted,
        "concentration_g_l": total_concentration,
        "efficiency_pct": total_efficiency,
        "total_initial_mass_g": total_initial_mass,
        "compound_results": results_by_compound
    }


def extraction_efficiency(
    t: float,
    S: float,
    T: float,
    P: float,
    k_eff: float,
    C_max: float,
    V_solvent: float,
    M_theoretical: float,
    eta_max: float = 0.95,
    S_opt: float = 10,
    alpha: float = 1.0
) -> tuple[float, float]:
    """
    Calculates extraction efficiency with thermodynamic constraints.
    Returns both efficiency and actual mass extracted.
    """
    # Base efficiency from mass transfer kinetics
    eta_kinetic = eta_max * (1 - np.exp(-k_eff * t)) * (S / S_opt) ** alpha

    # Solvent saturation limit
    eta_solvent = (C_max * V_solvent) / M_theoretical

    # Final efficiency limited by solvent saturation
    eta_final = min(eta_kinetic, eta_solvent)
    
    # Calculate actual mass extracted
    M_extracted = eta_final * M_theoretical

    return eta_final, M_extracted


def calculate_extraction_curve(
    initial_mass: float, 
    k_eff: float, 
    solubility_limit: float, 
    solvent_volume: float, 
    time_points: list,
    fast_factor: float = None,
    slow_factor: float = None,
    transition_point: float = None
):
    """
    Calculate extraction curve for a single compound.
    
    Uses two-phase kinetics model: dm/dt = k(t) × A × ΔC
    - Fast phase: Surface extraction with higher mass transfer
    - Slow phase: Diffusion-limited extraction from pore structure
    
    Parameters are loaded from centralized MassTransferParameters if not provided.
    
    Args:
        initial_mass: Initial mass of the compound in the plant material (g)
        k_eff: Mass transfer coefficient (min⁻¹)
        solubility_limit: Solubility limit of the compound in the solvent (g/L)
        solvent_volume: Volume of solvent (L)
        time_points: List of time points for the extraction curve (min)
        fast_factor: Multiplier for the fast extraction phase (default from MTP.FAST_FACTOR)
        slow_factor: Multiplier for the slow extraction phase (default from MTP.SLOW_FACTOR)
        transition_point: Fraction at which extraction transitions from fast to slow (default from MTP.TRANSITION_POINT)
        
    Returns:
        Tuple of (mass_extracted, concentration, efficiency) arrays
    """
    # Use centralized coefficients if not provided
    if fast_factor is None:
        fast_factor = MTP.FAST_FACTOR
    if slow_factor is None:
        slow_factor = MTP.SLOW_FACTOR
    if transition_point is None:
        transition_point = MTP.TRANSITION_POINT
    
    n_points = len(time_points)
    
    # Initialize arrays
    mass_extracted = [0.0] * n_points
    concentration = [0.0] * n_points
    efficiency = [0.0] * n_points if initial_mass > 0 else [0.0] * n_points
    
    # Parameters for two-phase extraction (from centralized coefficients)
    k_fast = k_eff * fast_factor  # Fast initial extraction rate
    k_slow = k_eff * slow_factor  # Slower diffusion-limited rate
    
    # Calculate extraction curve
    for i in range(1, n_points):
        dt = time_points[i] - time_points[i-1]
        
        # Determine which phase we're in
        if initial_mass > 0:
            extraction_ratio = mass_extracted[i-1] / initial_mass
            current_k = k_fast if extraction_ratio < transition_point else k_slow
        else:
            current_k = k_eff  # Use default k if no initial mass (avoiding division by zero)
        
        # Calculate extraction for this time step
        remaining_mass = initial_mass - mass_extracted[i-1]
        current_concentration = mass_extracted[i-1] / solvent_volume
        
        # Check if we're approaching solubility limit
        if current_concentration < solubility_limit and remaining_mass > 0:
            # Not limited by solubility
            extracted_this_step = current_k * remaining_mass * dt
            
            # Ensure we don't exceed solubility limit
            max_extractable_by_solubility = (solubility_limit - current_concentration) * solvent_volume
            extracted_this_step = min(extracted_this_step, max_extractable_by_solubility)
        else:
            # Limited by solubility or no remaining mass
            extracted_this_step = 0.0
        
        # Update values
        mass_extracted[i] = mass_extracted[i-1] + extracted_this_step
        concentration[i] = mass_extracted[i] / solvent_volume
        efficiency[i] = 100.0 * mass_extracted[i] / initial_mass if initial_mass > 0 else 0.0
    
    return mass_extracted, concentration, efficiency


def get_plant_extractables(plant_material):
    """
    Returns a list of compound objects with their concentrations in the plant material.
    
    This function handles different ways plant material compounds might be stored:
    1. Via a SimulationRunCompound table
    2. Via a PlantMaterialCompound table
    3. Via legacy percentage fields
    
    Args:
        plant_material: PlantMaterial object
        
    Returns:
        List of dictionaries with 'compound' and 'concentration' keys
    """
    extractables = []
    
    # Try to get compounds through the many-to-many relationship if it exists
    if hasattr(plant_material, 'plantmaterialcompound_set'):
        for compound_relation in plant_material.plantmaterialcompound_set.all():
            extractables.append({
                "compound": compound_relation.compound,
                "concentration": compound_relation.concentration_pct / 100.0  # Convert to fraction
            })
    # Check if it's available through run compounds
    elif hasattr(plant_material, 'simulationrun') and hasattr(plant_material.simulationrun, 'compounds'):
        for compound_relation in plant_material.simulationrun.compounds.all():
            extractables.append({
                "compound": compound_relation.compound,
                "concentration": compound_relation.concentration_pct / 100.0  # Convert to fraction
            })
    # Fall back to legacy percentage fields
    else:
        # If no relationships found, create generic compounds based on percentage fields
        from .compound_properties import COMPOUND_PROPERTIES
        from django.apps import apps
        
        # Get the Compound model
        Compound = apps.get_model('digital_twin', 'Compound')
        
        # Check if cannabinoid_percentage exists and is non-zero
        if hasattr(plant_material, 'cannabinoid_percentage') and plant_material.cannabinoid_percentage > 0:
            # Try to find existing cannabinoid compounds
            try:
                cannabinoid = Compound.objects.filter(chemical_class='cannabinoid').first()
                if cannabinoid:
                    extractables.append({
                        "compound": cannabinoid,
                        "concentration": plant_material.cannabinoid_percentage / 100.0  # Convert to fraction
                    })
            except:
                # If no cannabinoid compounds in the database, we can't add them to extractables
                print("Warning: No cannabinoid compounds found in the database")
        
        # Check other percentage fields similarly
        if hasattr(plant_material, 'terpene_percentage') and getattr(plant_material, 'terpene_percentage', 0) > 0:
            try:
                terpene = Compound.objects.filter(chemical_class='terpene').first()
                if terpene:
                    extractables.append({
                        "compound": terpene,
                        "concentration": plant_material.terpene_percentage / 100.0
                    })
            except:
                print("Warning: No terpene compounds found in the database")
    
    # If still no extractables, log a warning
    if not extractables:
        print(f"Warning: No extractable compounds found for plant material {plant_material}.")
        print("Using default cannabinoid percentage if available.")
        
        # Use the cannabinoid_percentage as a last resort
        if hasattr(plant_material, 'cannabinoid_percentage') and plant_material.cannabinoid_percentage > 0:
            # Create a generic extractable with properties from our centralized properties
            extractables.append({
                "compound": "generic_cannabinoid",
                "concentration": plant_material.cannabinoid_percentage / 100.0,
                "is_generic": True  # Flag that this is not an actual Compound object
            })
    
    return extractables


# Example Parameters - COMMENTED OUT FOR MIGRATIONS
# t = 30   # Extraction time in minutes
# S = 8    # Solvent-to-feed ratio (mL/g)
# T = 25   # Temperature in °C
# P = 1    # Pressure in bar
# M_theoretical = 10  # Theoretical max extractable mass (g)
# V_solvent = 50      # Total solvent volume in mL

# # Get precomputed parameters once
# params = precompute_extraction_params("plant_material_example", "solvent_example", T, P)
# k_eff = params["k_eff"]
# C_max = params["solubility_limit"]

# # Compute extraction efficiency
# eta_final, M_extracted = extraction_efficiency(
#     t, S, T, P, k_eff=k_eff, M_theoretical=M_theoretical, V_solvent=V_solvent, C_max=C_max
# )

# print(eta_final, M_extracted)

