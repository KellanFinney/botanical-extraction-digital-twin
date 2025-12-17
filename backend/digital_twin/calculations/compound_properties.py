"""
Standardized physical and thermodynamic properties for compounds
used in extraction simulations.

This file serves as a central repository of authoritative values for 
compounds when database values are unavailable.

Properties can be overridden via environment variables for proprietary
implementations. Environment variable format:
    COMPOUND_<NAME>_<PROPERTY>=<VALUE>

Example:
    COMPOUND_THC_TC=1074.44
    COMPOUND_THC_PC_BAR=16.657

All density values are in kg/m³
Temperature values in K
Pressure values in bar
"""

import os
from typing import Dict, Any, Optional


def _get_env_float(key: str, default: float) -> float:
    """Get float value from environment variable or use default."""
    value = os.environ.get(key)
    if value is not None:
        try:
            return float(value)
        except ValueError:
            pass
    return default


def _get_compound_property(compound_name: str, property_name: str, default: float) -> float:
    """
    Get compound property from environment variable or use default.
    
    Environment variable format: COMPOUND_<NAME>_<PROPERTY>
    Example: COMPOUND_THC_TC=1074.44
    """
    # Normalize compound name (replace special chars, uppercase)
    normalized_name = compound_name.upper().replace('-', '_').replace('β', 'BETA').replace('α', 'ALPHA')
    env_key = f"COMPOUND_{normalized_name}_{property_name.upper()}"
    return _get_env_float(env_key, default)


def _build_compound_properties(name: str, defaults: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build compound properties dictionary with environment variable overrides.
    
    Args:
        name: Compound name for environment variable prefix
        defaults: Default property values
        
    Returns:
        Dictionary with potentially overridden values
    """
    result = {}
    for key, default_value in defaults.items():
        if isinstance(default_value, (int, float)):
            result[key] = _get_compound_property(name, key, default_value)
        else:
            result[key] = default_value
    return result


# =============================================================================
# SOLVENT PROPERTIES
# =============================================================================
# Association factor φ for Wilke-Chang: 1.0 for non-associated, 2.6 for water, 1.5 for ethanol

_BUTANE_DEFAULTS = {
    "Tc": 425.12,               # K - Critical temperature
    "Pc_bar": 37.96,            # bar - Critical pressure
    "acentric_factor": 0.349,   # dimensionless - Acentric factor (ω)
    "molecular_weight": 58.12,  # g/mol
    "density": 573.0,           # kg/m³ (liquid at boiling point)
    "Tboil": 272.65,            # K - Normal boiling point
    "chemical_class": "solvent",
    "association_factor": 1.0   # Non-associated solvent (Wilke-Chang)
}

_PROPANE_DEFAULTS = {
    "Tc": 369.8,                # K
    "Pc_bar": 42.48,            # bar
    "acentric_factor": 0.152,   # dimensionless
    "molecular_weight": 44.1,   # g/mol
    "density": 493.0,           # kg/m³
    "Tboil": 231.1,             # K
    "chemical_class": "solvent",
    "association_factor": 1.0   # Non-associated solvent
}

_ETHANOL_DEFAULTS = {
    "Tc": 514.0,                # K
    "Pc_bar": 61.37,            # bar
    "acentric_factor": 0.644,   # dimensionless
    "molecular_weight": 46.07,  # g/mol
    "density": 789.0,           # kg/m³
    "Tboil": 351.5,             # K
    "chemical_class": "solvent",
    "association_factor": 1.5   # Hydrogen-bonding solvent
}

# =============================================================================
# CANNABINOID PROPERTIES
# =============================================================================

_THC_DEFAULTS = {
    "Tc": 1074.44,              # K - Estimated critical temperature
    "Pc_bar": 16.657,           # bar - Estimated critical pressure
    "acentric_factor": 0.221,   # dimensionless
    "molecular_weight": 314.47, # g/mol - Δ9-THC
    "density": 940.0,           # kg/m³
    "Tboil": 428.0,             # K (estimated)
    "chemical_class": "cannabinoid"
}

_CBD_DEFAULTS = {
    "Tc": 1030.0,               # K (estimated)
    "Pc_bar": 18.0,             # bar (estimated) 
    "acentric_factor": 0.230,   # dimensionless
    "molecular_weight": 314.47, # g/mol
    "density": 960.0,           # kg/m³
    "Tboil": 430.0,             # K (estimated)
    "chemical_class": "cannabinoid"
}

# =============================================================================
# TERPENE PROPERTIES
# =============================================================================

_LIMONENE_DEFAULTS = {
    "Tc": 698.0,                # K
    "Pc_bar": 27.4,             # bar
    "acentric_factor": 0.382,   # dimensionless
    "molecular_weight": 136.23, # g/mol
    "density": 841.0,           # kg/m³
    "Tboil": 447.0,             # K
    "chemical_class": "terpene"
}

_BETA_MYRCENE_DEFAULTS = {
    "Tc": 690.0,                # K
    "Pc_bar": 28.5,             # bar
    "acentric_factor": 0.375,   # dimensionless
    "molecular_weight": 136.23, # g/mol
    "density": 794.0,           # kg/m³
    "Tboil": 440.0,             # K
    "chemical_class": "terpene"
}

_LINALOOL_DEFAULTS = {
    "Tc": 710.0,                # K
    "Pc_bar": 27.5,             # bar
    "acentric_factor": 0.462,   # dimensionless
    "molecular_weight": 154.25, # g/mol
    "density": 858.0,           # kg/m³
    "Tboil": 471.0,             # K
    "chemical_class": "terpene"
}

_HUMULENE_DEFAULTS = {
    "Tc": 730.0,                # K
    "Pc_bar": 30.0,             # bar
    "acentric_factor": 0.420,   # dimensionless
    "molecular_weight": 204.35, # g/mol
    "density": 881.0,           # kg/m³
    "Tboil": 476.0,             # K
    "chemical_class": "terpene"
}

_BORNEOL_DEFAULTS = {
    "Tc": 710.0,                # K
    "Pc_bar": 30.0,             # bar
    "acentric_factor": 0.441,   # dimensionless
    "molecular_weight": 154.25, # g/mol
    "density": 1011.0,          # kg/m³
    "Tboil": 478.0,             # K
    "chemical_class": "terpene"
}

_ALPHA_PINENE_DEFAULTS = {
    "Tc": 655.0,                # K
    "Pc_bar": 29.5,             # bar
    "acentric_factor": 0.329,   # dimensionless
    "molecular_weight": 136.23, # g/mol
    "density": 858.0,           # kg/m³
    "Tboil": 430.0,             # K
    "chemical_class": "terpene"
}

# =============================================================================
# GENERIC/DEFAULT PROPERTIES
# =============================================================================

_GENERIC_DEFAULTS = {
    "Tc": 500.0,                # K (neutral value)
    "Pc_bar": 40.0,             # bar (neutral value)
    "acentric_factor": 0.3,     # dimensionless (neutral value)
    "molecular_weight": 100.0,  # g/mol (neutral value)
    "density": 800.0,           # kg/m³ (neutral value)
    "Tboil": 350.0,             # K (neutral value)
    "chemical_class": "other"
}

_GENERIC_CANNABINOID_DEFAULTS = {
    "Tc": 1074.44,              # K (based on THC)
    "Pc_bar": 16.657,           # bar  
    "acentric_factor": 0.221,   # dimensionless
    "molecular_weight": 314.47, # g/mol
    "density": 940.0,           # kg/m³
    "Tboil": 428.0,             # K (estimated)
    "chemical_class": "cannabinoid"
}

_GENERIC_TERPENE_DEFAULTS = {
    "Tc": 690.0,                # K (based on β-myrcene)
    "Pc_bar": 28.5,             # bar
    "acentric_factor": 0.375,   # dimensionless
    "molecular_weight": 136.23, # g/mol
    "density": 794.0,           # kg/m³
    "Tboil": 440.0,             # K
    "chemical_class": "terpene"
}


# =============================================================================
# BUILD COMPOUND PROPERTIES DICTIONARY WITH ENV OVERRIDES
# =============================================================================

# Dictionary of known compound properties with authoritative values
# Each compound's properties can be overridden via environment variables
COMPOUND_PROPERTIES: Dict[str, Dict[str, Any]] = {
    # Solvents
    "butane": _build_compound_properties("butane", _BUTANE_DEFAULTS),
    "propane": _build_compound_properties("propane", _PROPANE_DEFAULTS),
    "ethanol": _build_compound_properties("ethanol", _ETHANOL_DEFAULTS),
    
    # Cannabinoids
    "THC": _build_compound_properties("THC", _THC_DEFAULTS),
    "CBD": _build_compound_properties("CBD", _CBD_DEFAULTS),
    
    # Terpenes
    "limonene": _build_compound_properties("limonene", _LIMONENE_DEFAULTS),
    "β-myrcene": _build_compound_properties("beta_myrcene", _BETA_MYRCENE_DEFAULTS),
    "linalool": _build_compound_properties("linalool", _LINALOOL_DEFAULTS),
    "humulene": _build_compound_properties("humulene", _HUMULENE_DEFAULTS),
    "borneol": _build_compound_properties("borneol", _BORNEOL_DEFAULTS),
    "α-pinene": _build_compound_properties("alpha_pinene", _ALPHA_PINENE_DEFAULTS),
    
    # Generic/default values
    "generic": _build_compound_properties("generic", _GENERIC_DEFAULTS),
    "generic_cannabinoid": _build_compound_properties("generic_cannabinoid", _GENERIC_CANNABINOID_DEFAULTS),
    "generic_terpene": _build_compound_properties("generic_terpene", _GENERIC_TERPENE_DEFAULTS),
}


# =============================================================================
# REQUIRED PROPERTIES FOR CALCULATIONS
# =============================================================================

# Required properties for different calculations
REQUIRED_PROPERTIES = {
    "eos": ["Tc", "Pc_bar", "acentric_factor"],
    "mass_transfer": ["molecular_weight", "density"],
    "all": ["Tc", "Pc_bar", "acentric_factor", "molecular_weight", "density"]
}


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_compound_defaults(compound_name: str) -> Optional[Dict[str, Any]]:
    """
    Get default properties for a compound by name.
    
    Args:
        compound_name: Name of the compound (case-insensitive)
        
    Returns:
        Dictionary of properties or None if not found
    """
    # Try exact match first
    if compound_name in COMPOUND_PROPERTIES:
        return COMPOUND_PROPERTIES[compound_name]
    
    # Try case-insensitive match
    for key in COMPOUND_PROPERTIES:
        if key.lower() == compound_name.lower():
            return COMPOUND_PROPERTIES[key]
    
    # Try partial match
    for key in COMPOUND_PROPERTIES:
        if key.lower() in compound_name.lower() or compound_name.lower() in key.lower():
            return COMPOUND_PROPERTIES[key]
    
    return None


def list_available_compounds() -> list:
    """Return list of all available compound names."""
    return list(COMPOUND_PROPERTIES.keys())


def get_property_value(compound_name: str, property_name: str) -> Optional[float]:
    """
    Get a specific property value for a compound.
    
    Args:
        compound_name: Name of the compound
        property_name: Name of the property
        
    Returns:
        Property value or None if not found
    """
    props = get_compound_defaults(compound_name)
    if props:
        return props.get(property_name)
    return None


def print_compound_properties(compound_name: str = None):
    """
    Print properties for debugging.
    
    Args:
        compound_name: Optional specific compound to print. If None, prints all.
    """
    import json
    
    if compound_name:
        props = get_compound_defaults(compound_name)
        if props:
            print(f"\n{compound_name}:")
            print(json.dumps(props, indent=2))
        else:
            print(f"Compound '{compound_name}' not found")
    else:
        print("\n" + "=" * 60)
        print("AVAILABLE COMPOUND PROPERTIES")
        print("=" * 60)
        for name, props in COMPOUND_PROPERTIES.items():
            print(f"\n{name}:")
            print(json.dumps(props, indent=2))
        print("=" * 60)
