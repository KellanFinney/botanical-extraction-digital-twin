# thermo_calcs.py
"""
Thermodynamic calculations for the digital twin simulation.

This module contains all the thermodynamic calculations needed for the extraction
simulation, including:
- Peng-Robinson and Soave-Redlich-Kwong equations of state
- Wilke-Chang molecular diffusivity correlation
- Wakao-Funazkri mass transfer correlation
- Hansen solubility parameters
- Empirical solubility models

All model coefficients are loaded from the centralized coefficients.py module,
which supports environment variable overrides for proprietary implementations.
"""

import math
import numpy as np
from typing import Dict
import json
import scipy.optimize
import logging
from digital_twin.models import ThermoCalculationRecord

# Import the compound properties from the dedicated file
from .compound_properties import COMPOUND_PROPERTIES, REQUIRED_PROPERTIES

# Import centralized coefficients - these can be overridden via environment variables
from .coefficients import (
    R_GAS,
    PengRobinsonCoefficients as PR,
    SoaveRedlichKwongCoefficients as SRK,
    WilkeChangCoefficients as WC,
    WakaoFunazkriCoefficients as WF,
    BruggemanCoefficients as Bruggeman,
    HansenSolubilityCoefficients as HSP,
    EmpiricalSolubilityCoefficients as EmpSol,
    ButaneReferenceProperties as ButaneRef,
    MassTransferParameters as MTP,
    NumericalParameters as NumParams,
)

# Universal gas constant (SI units: J/mol·K) - from coefficients
R = R_GAS

# Define KNOWN_COMPOUND_DEFAULTS for backward compatibility
KNOWN_COMPOUND_DEFAULTS = COMPOUND_PROPERTIES

logger = logging.getLogger(__name__)


#############################################
# DATABASE PROPERTY FETCHING
#############################################

def get_compound_props(compound) -> dict:
    """
    Fetch and validate compound properties from the database.
    Falls back to centralized compound properties if database values are not available.
    Returns a dictionary with standardized property names.
    
    Args:
        compound: A Compound model instance
        
    Returns:
        Dictionary containing standardized compound properties
    """
    MIN_VALUE = NumParams.MIN_VALUE
    props = {}
    used_fallbacks = []
    
    # Get compound information
    compound_name = getattr(compound, 'name', 'Unknown').lower()
    compound_type = getattr(compound, 'compound_type', 'Unknown')
    compound_class = getattr(compound, 'chemical_class', 'Unknown')
    
    print(f"\n==== Getting properties for compound: {compound_name} ====")
    print(f"  Type: {compound_type}, Class: {compound_class}")
    
    # Determine which known compound this might be
    known_type = None
    for key in COMPOUND_PROPERTIES:
        if key.lower() in compound_name.lower():
            known_type = key
            break
    
    # If not found by name, try by chemical class
    if not known_type and compound_class:
        # Look for generic defaults based on chemical class
        generic_class_key = f"generic_{compound_class.lower()}"
        if generic_class_key in COMPOUND_PROPERTIES:
            known_type = generic_class_key
    
    # Helper function to get a property with fallback
    def fetch_property(property_name, db_names=None):
        if db_names is None:
            db_names = [property_name]
            
        # Try to get from database first
        if hasattr(compound, 'compoundphysicalproperty_set'):
            for db_name in db_names:
                try:
                    prop_obj = compound.compoundphysicalproperty_set.get(property_name=db_name)
                    value = max(MIN_VALUE, prop_obj.value)
                    print(f"  Found {property_name} in DB: {value}")
                    return value
                except:
                    pass
        
        # If not in DB, use known compound defaults if available
        if known_type and property_name in COMPOUND_PROPERTIES[known_type]:
            value = COMPOUND_PROPERTIES[known_type][property_name]
            used_fallbacks.append(property_name)
            print(f"  Using {known_type}-specific default for {property_name}: {value}")
            return value
            
        # Otherwise use generic defaults
        if property_name in COMPOUND_PROPERTIES["generic"]:
            value = COMPOUND_PROPERTIES["generic"][property_name]
            used_fallbacks.append(property_name)
            print(f"  Using generic default for {property_name}: {value}")
            return value
            
        # If all else fails
        print(f"  WARNING: Could not find {property_name} in any source!")
        return None
    
    # Fetch critical properties with standardized names
    props["Tc"] = fetch_property("Tc", ["Tc", "critical_temperature"])
    props["Pc_bar"] = fetch_property("Pc_bar", ["Pc", "Pc_bar", "critical_pressure"])
    
    # Unit conversion for pressure if needed (e.g., kPa to bar)
    if hasattr(compound, 'compoundphysicalproperty_set'):
        try:
            pc_obj = compound.compoundphysicalproperty_set.get(
                property_name__in=["Pc", "Pc_bar", "critical_pressure"]
            )
            if pc_obj.unit and 'kPa' in pc_obj.unit:
                props["Pc_bar"] = props["Pc_bar"] / 100.0
                print(f"  Converting pressure from kPa to bar: {pc_obj.value} kPa = {props['Pc_bar']} bar")
        except:
            pass
    
    # Try to get acentric factor, or calculate it if possible
    props["acentric_factor"] = fetch_property("acentric_factor", ["acentric_factor", "omega"])
    
    # If acentric factor isn't available and we have Tc, Pc and Tboil, calculate it
    if props["acentric_factor"] is None and props["Tc"] is not None and props["Pc_bar"] is not None:
        tboil = fetch_property("Tboil", ["Tboil", "boiling_point"])
        if tboil:
            try:
                # Calculate saturation pressure at Tr=0.7
                Tr = 0.7
                T = Tr * props["Tc"]
                Psat = peng_robinson_sat_pressure(
                    T=T, 
                    Tc=props["Tc"], 
                    Pc=props["Pc_bar"], 
                    omega=0.0  # Initial guess
                )
                
                # Calculate acentric factor
                omega = -math.log10(Psat / props["Pc_bar"]) - 1.0
                props["acentric_factor"] = omega
                used_fallbacks.append("acentric_factor (calculated)")
                print(f"  Calculated acentric factor: {omega}")
            except Exception as e:
                print(f"  Error calculating acentric factor: {str(e)}")
    
    # Fetch other properties
    props["molecular_weight"] = fetch_property("molecular_weight", ["molecular_weight", "mw"])
    props["density"] = fetch_property("density")
    props["Tboil"] = fetch_property("Tboil", ["Tboil", "boiling_point"])
    
    # Validate that we have all required properties
    missing = [p for p in REQUIRED_PROPERTIES["all"] if props.get(p) is None]
    if missing:
        print(f"  WARNING: Missing required properties: {', '.join(missing)}")
    
    # Log summary of property gathering
    print(f"\n  Final properties for {compound_name}:")
    for k, v in props.items():
        print(f"    {k} = {v}")
    
    if used_fallbacks:
        print(f"  Note: Used fallbacks for: {', '.join(used_fallbacks)}")
    
    return props


def get_plant_material_props(plant_material) -> dict:
    """
    Get properties for plant material (not a compound)
    """
    print(f"\n==== Getting properties for plant material: {plant_material.strain} ====")
    print(f"  Mass: {plant_material.mass} g")
    print(f"  Cannabinoid percentage: {plant_material.cannabinoid_percentage}")
    
    # Return properties needed for extraction calculation
    props = {
        'mass': plant_material.mass,
        'cannabinoid_percentage': plant_material.cannabinoid_percentage,
        'particle_size': plant_material.particle_size,
        'bed_porosity': plant_material.bed_porosity,
        'effective_diffusivity': plant_material.effective_diffusivity
    }
    
    print(f"  Plant material properties: {props}")
    return props


#############################################
# PENG-ROBINSON EOS FUNCTIONS
#############################################

def peng_robinson_sat_pressure(T, Tc, Pc, omega, initial_guess=None):
    """
    Computes saturation pressure (Psat) for a pure component using
    the Peng-Robinson equation of state with Newton iteration.
    
    Reference: Peng, D.-Y. and Robinson, D.B. (1976). Ind. Eng. Chem. Fundam.
    
    Parameters:
        T : float - Temperature [K]
        Tc: float - Critical temperature [K]
        Pc: float - Critical pressure [bar]
        omega: float - Acentric factor (dimensionless)
        initial_guess: float, optional - Initial guess for Psat
    
    Returns:
        float: Saturation pressure in bar.
    """
    print(f"\nCalculating PR saturation pressure:")
    print(f"  T = {T} K, Tc = {Tc} K, Pc = {Pc} bar, omega = {omega}")
    
    MIN_VALUE = NumParams.MIN_VALUE
    if T <= 0 or Tc <= 0 or Pc <= 0:
        print(f"Invalid T, Tc, or Pc: T={T}, Tc={Tc}, Pc={Pc}")
        return MIN_VALUE
    if T >= Tc:
        print(f"Temperature {T} exceeds critical temperature {Tc}")
        return Pc  # Return Pc if above critical
    P_guess = max(MIN_VALUE, initial_guess) if initial_guess is not None else 0.5 * Pc
    print(f"  Initial P_guess = {P_guess} bar")
    
    try:
        max_iter = NumParams.MAX_ITERATIONS
        tol = NumParams.TOLERANCE
        for i in range(max_iter):
            f_val, f_deriv = _fugacity_difference_and_derivative(T, P_guess, Tc, Pc, omega)
            if abs(f_deriv) < MIN_VALUE:
                f_deriv = MIN_VALUE if f_deriv >= 0 else -MIN_VALUE
            P_new = P_guess - f_val / f_deriv
            P_new = max(MIN_VALUE, min(P_new, NumParams.PRESSURE_SAFETY * Pc))
            if abs(P_new - P_guess) < tol:
                print(f"  Converged to P_sat = {P_new} bar")
                return P_new
            P_guess = P_new
    except Exception as e:
        print(f"Error in PR iteration: {str(e)}")
        return 0.5 * Pc
    print("PR saturation pressure did not converge")
    return 0.5 * Pc


def _fugacity_difference_and_derivative(T, P, Tc, Pc, omega):
    """Calculate fugacity difference and its derivative for Newton iteration."""
    MIN_VALUE = NumParams.MIN_VALUE
    try:
        phiL = _peng_robinson_fugacity_coeff(T, P, Tc, Pc, omega, phase='liquid')
        phiV = _peng_robinson_fugacity_coeff(T, P, Tc, Pc, omega, phase='vapor')
        f_val = phiL - phiV
        dP = max(MIN_VALUE, 1e-3 * P)
        phiL_up = _peng_robinson_fugacity_coeff(T, P + dP, Tc, Pc, omega, phase='liquid')
        phiV_up = _peng_robinson_fugacity_coeff(T, P + dP, Tc, Pc, omega, phase='vapor')
        f_val_up = phiL_up - phiV_up
        f_deriv = (f_val_up - f_val) / dP
        if abs(f_deriv) < MIN_VALUE:
            f_deriv = MIN_VALUE if f_deriv >= 0 else -MIN_VALUE
        return f_val, f_deriv
    except Exception as e:
        print(f"Warning: Fugacity calculation failed: {str(e)}")
        return 0.0, MIN_VALUE


def _peng_robinson_fugacity_coeff(T, P, Tc, Pc, omega, phase='vapor'):
    """
    Calculate fugacity coefficient using Peng-Robinson EOS.
    
    Uses coefficients from centralized coefficients.py:
    - PR.OMEGA_A (0.45724) for 'a' parameter
    - PR.OMEGA_B (0.07780) for 'b' parameter
    - PR.KAPPA_0, PR.KAPPA_1, PR.KAPPA_2 for kappa correlation
    """
    MIN_VALUE = NumParams.MIN_VALUE
    if T <= 0 or Tc <= 0 or Pc <= 0:
        raise ValueError(f"Invalid T, Tc, or Pc: T={T}, Tc={Tc}, Pc={Pc}")
    
    Tr = max(MIN_VALUE, T / Tc)
    Pr = max(MIN_VALUE, P / Pc)
    
    # Use centralized PR coefficients for kappa calculation
    # κ = KAPPA_0 + KAPPA_1*ω - KAPPA_2*ω²
    kappa = PR.get_kappa(omega)
    
    # Alpha function: α(T) = [1 + κ(1 - √Tr)]²
    alpha = (1 + kappa * (1 - math.sqrt(Tr)))**2
    
    # Dimensionless parameters using PR coefficients
    # A = OMEGA_A * α / Tr² * Pr
    A = PR.OMEGA_A * alpha / (Tr**2) * Pr
    # B = OMEGA_B / Tr * Pr
    B = max(MIN_VALUE, PR.OMEGA_B / Tr * Pr)
    
    Z_roots = _solve_cubic_pr(A, B)
    if not Z_roots:
        return 1.0
    Z = max(max(Z_roots), B + MIN_VALUE) if phase == 'vapor' else max(min(Z_roots), B + MIN_VALUE)
    
    try:
        log_term1 = max(MIN_VALUE, Z - B)
        log_term2 = max(MIN_VALUE, (Z + (1 + math.sqrt(2)) * B) / (Z + (1 - math.sqrt(2)) * B))
        ln_phi = (Z - 1) - math.log(log_term1) - (A / (2 * math.sqrt(2) * B)) * math.log(log_term2)
        return math.exp(ln_phi)
    except Exception as e:
        print(f"Warning: ln(phi) calculation failed: {str(e)}")
        return 1.0


def _solve_cubic_pr(A, B):
    """
    Solve the cubic equation for Peng-Robinson EOS.
    Z³ - (1-B)Z² + (A-3B²-2B)Z - (AB-B²-B³) = 0
    """
    c2 = -(1.0 - B)
    c1 = (A - 3.0 * B**2 - 2.0 * B)
    c0 = -(A * B - B**2 - B**3)
    coeffs = [1.0, c2, c1, c0]
    roots = np.roots(coeffs)
    real_roots = [r.real for r in roots if abs(r.imag) < 1e-9]
    real_roots.sort()
    return real_roots


#############################################
# SOAVE-REDLICH-KWONG EOS FUNCTIONS
#############################################

def soave_redlich_kwong_sat_pressure(T, Tc, Pc, omega, initial_guess=None):
    """
    Calculate saturation pressure using the Soave-Redlich-Kwong equation of state.
    
    Reference: Soave, G. (1972). Equilibrium constants from a modified 
    Redlich-Kwong equation of state. Chemical Engineering Science, 27(6), 1197-1203.
    
    Uses coefficients from centralized coefficients.py:
    - SRK.OMEGA_A (0.42747) for 'a' parameter
    - SRK.OMEGA_B (0.08664) for 'b' parameter
    - SRK.M_0, SRK.M_1, SRK.M_2 for m correlation
    
    Args:
        T: Temperature in K
        Tc: Critical temperature in K
        Pc: Critical pressure in bar
        omega: Acentric factor
        initial_guess: Initial guess for saturation pressure in bar
        
    Returns:
        Saturation pressure in bar
    """
    # Convert pressure from bar to Pa for calculations
    Pc_pa = Pc * 1e5
    
    # SRK EOS parameters
    Tr = T / Tc
    
    # Calculate m parameter using centralized SRK coefficients
    # m = M_0 + M_1*ω - M_2*ω²
    m = SRK.get_m(omega)
    alpha = (1 + m * (1 - math.sqrt(Tr)))**2
    
    # Calculate a and b using SRK coefficients
    # a_c = OMEGA_A * R² * Tc² / Pc
    a = SRK.OMEGA_A * (R_GAS**2 * Tc**2) / Pc_pa
    a_alpha = a * alpha  # Temperature-dependent a parameter
    # b = OMEGA_B * R * Tc / Pc
    b = SRK.OMEGA_B * R_GAS * Tc / Pc_pa
    
    # Define the fugacity difference function for SRK
    def fugacity_difference(P_bar):
        P = P_bar * 1e5  # Convert from bar to Pa
        
        # Calculate vapor phase fugacity coefficient
        A_v = a_alpha * P / (R_GAS**2 * T**2)
        B_v = b * P / (R_GAS * T)
        Z_v = max(_solve_cubic_srk(A_v, B_v))  # Take largest root for vapor
        
        ln_phi_v = Z_v - 1 - math.log(Z_v - B_v) - A_v/B_v * math.log(1 + B_v/Z_v)
        phi_v = math.exp(ln_phi_v)
        
        # Calculate liquid phase fugacity coefficient
        A_l = A_v
        B_l = B_v
        Z_l = min(_solve_cubic_srk(A_l, B_l))  # Take smallest root for liquid
        
        ln_phi_l = Z_l - 1 - math.log(Z_l - B_l) - A_l/B_l * math.log(1 + B_l/Z_l)
        phi_l = math.exp(ln_phi_l)
        
        # Return difference in fugacities
        return phi_v - phi_l
    
    # Set initial guess
    if initial_guess is None:
        # Antoine-like expression for initial guess
        initial_guess = Pc * math.exp(7.0 * (1.0 - Tc / T))
    
    # Find pressure where fugacity difference is zero
    try:
        result = scipy.optimize.fsolve(fugacity_difference, initial_guess)
        P_sat = result[0]
        return P_sat
    except:
        # Fallback to simpler estimation
        return Pc * math.exp(7.0 * (1.0 - Tc / T))


def _solve_cubic_srk(A, B):
    """
    Solve the cubic equation for Soave-Redlich-Kwong EOS.
    Z³ - Z² + Z(A-B-B²) - AB = 0
    
    Args:
        A, B: SRK EOS parameters
        
    Returns:
        Array of roots
    """
    a = 1.0
    b = -1.0
    c = A - B - B**2
    d = -A*B
    
    # Use numpy to find roots
    roots = np.roots([a, b, c, d])
    
    # Keep only real roots
    real_roots = [root.real for root in roots if abs(root.imag) < 1e-10]
    
    return real_roots


def antoine_pressure(T, A, B, C):
    """Calculate vapor pressure using Antoine equation."""
    return math.pow(10, A - B/(T + C))


#############################################
# SOLUBILITY & MASS TRANSFER FUNCTIONS
#############################################

def calculate_hansen_solubility(solute: Dict, solvent: Dict, temperature_k: float) -> float:
    """
    Calculate Hansen solubility using Hansen Solubility Parameters (HSP).
    
    Ra = √[DISPERSIVE_FACTOR*(δD2-δD1)² + (δP2-δP1)² + (δH2-δH1)²]
    
    Uses coefficients from centralized coefficients.py.
    """
    delta_d_solute = solute.get('dispersive_parameter', 0)
    delta_p_solute = solute.get('polar_parameter', 0)
    delta_h_solute = solute.get('hydrogen_parameter', 0)
    delta_d_solvent = solvent.get('dispersive_parameter', 0)
    delta_p_solvent = solvent.get('polar_parameter', 0)
    delta_h_solvent = solvent.get('hydrogen_parameter', 0)
    
    # Calculate Ra using HSP coefficients
    Ra2 = (HSP.DISPERSIVE_FACTOR * (delta_d_solvent - delta_d_solute)**2 + 
           (delta_p_solvent - delta_p_solute)**2 + 
           (delta_h_solvent - delta_h_solute)**2)
    Ra = math.sqrt(Ra2)
    
    # Temperature correction using HSP coefficients
    temp_factor = math.exp(HSP.TEMP_CORRECTION_FACTOR * (temperature_k - HSP.T_REF))
    
    max_solubility = 1000.0
    return max_solubility * math.exp(-Ra/50.0) * temp_factor


def calculate_mass_transfer_coefficient(
    solute, 
    solvent, 
    temperature_k, 
    pressure_bar,
    particle_diameter_m: float = 0.5e-3,
    bed_porosity: float = 0.4,
    superficial_velocity: float = None
) -> float:
    """
    Calculate mass transfer coefficient using Wakao-Funazkri correlation.
    
    Wakao-Funazkri (1978):
        Sh = CONSTANT + COEFFICIENT × Re^RE_EXP × Sc^SC_EXP
        
    Where:
        Re = ρ × u × d_p / μ  (Reynolds number)
        Sc = μ / (ρ × D_AB)   (Schmidt number)
        
    Specific interfacial area:
        k_L × a = (6 × (1 - ε) / d_p) × k_L
        
    Uses coefficients from centralized coefficients.py.
        
    Reference: 
        - Wakao, N. and Funazkri, T. (1978). Chem. Eng. Sci., 33(10), 1375-1384.
        - PDF spec Equations (10), (11), (12)
    """
    MIN_VALUE = NumParams.MIN_VALUE
    
    # Use default superficial velocity from coefficients if not provided
    if superficial_velocity is None:
        superficial_velocity = MTP.DEFAULT_VELOCITY
    
    print(f"\n==== Calculating mass transfer coefficient (Wakao-Funazkri) ====")
    print(f"  Temperature: {temperature_k} K, Pressure: {pressure_bar} bar")
    print(f"  Particle diameter: {particle_diameter_m*1000:.2f} mm")
    print(f"  Bed porosity: {bed_porosity:.2f}")
    
    try:
        # Get molecular properties
        Mw_solvent = solvent.get('molecular_weight', 58.12)  # g/mol (butane)
        Mw_solute = solute.get('molecular_weight', 314.47)   # g/mol (THC)
        density_solute = solute.get('density', 940.0)        # kg/m³
        
        # Solvent density at operating conditions using ButaneRef coefficients
        # For liquid butane: ~580 kg/m³ at -20°C, varies with T and P
        rho_solvent = ButaneRef.RHO_REF * (1.0 - 0.001 * (temperature_k - ButaneRef.T_REF))
        rho_solvent = max(ButaneRef.RHO_MIN, min(rho_solvent, ButaneRef.RHO_MAX))
        
        # Solvent viscosity at operating conditions using ButaneRef coefficients
        # μ = μ_ref × exp(B × (1/T - 1/T_ref))
        mu_ref = ButaneRef.MU_REF * 1e-3  # Convert from mPa·s to Pa·s
        mu = mu_ref * math.exp(ButaneRef.VISCOSITY_B * (1.0/temperature_k - 1.0/ButaneRef.T_REF))
        mu = max(ButaneRef.MU_MIN * 1e-3, min(mu, ButaneRef.MU_MAX * 1e-3))
        
        # Molecular diffusivity using Wilke-Chang (WC coefficients)
        # D_AB = COEFFICIENT × √(φ·M_B) × T / (μ × V_A^VOL_EXP)  [cm²/s]
        phi = solvent.get('association_factor', WC.PHI_NONASSOCIATED)
        density_g_cm3 = density_solute / 1000.0
        Vm_solute = Mw_solute / density_g_cm3  # cm³/mol
        mu_cP = mu * 1000  # Convert Pa·s to cP (mPa·s)
        
        D_AB_cm2s = WC.COEFFICIENT * math.sqrt(phi * Mw_solvent) * temperature_k / (mu_cP * Vm_solute**WC.VOLUME_EXPONENT)
        D_AB = D_AB_cm2s * 1e-4  # Convert to m²/s
        D_AB = max(1e-10, D_AB)
        
        # Reynolds number: Re = ρ × u × d_p / μ
        u = superficial_velocity
        d_p = particle_diameter_m
        Re = rho_solvent * u * d_p / mu
        Re = max(0.01, Re)
        
        # Schmidt number: Sc = μ / (ρ × D_AB)
        Sc = mu / (rho_solvent * D_AB)
        Sc = max(1.0, Sc)
        
        # Sherwood number using Wakao-Funazkri coefficients
        # Sh = CONSTANT + COEFFICIENT × Re^RE_EXP × Sc^SC_EXP
        Sh = WF.sherwood(Re, Sc)
        
        # Mass transfer coefficient: k_L = Sh × D_AB / d_p
        k_L = Sh * D_AB / d_p
        
        # Specific interfacial area: a = 6 × (1 - ε) / d_p
        epsilon = bed_porosity
        a = 6.0 * (1.0 - epsilon) / d_p
        
        # Volumetric mass transfer coefficient: k_L × a (s⁻¹)
        kLa = k_L * a
        
        # Convert to min⁻¹ for consistency with extraction model
        k_mt = kLa * 60.0
        
        # Apply pressure correction using MTP coefficients
        pressure_factor = max(1.0, pressure_bar ** MTP.PRESSURE_CORRECTION_EXP)
        k_mt = k_mt * pressure_factor
        
        # Ensure reasonable bounds using MTP coefficients
        k_mt = max(MTP.K_MIN, min(k_mt, MTP.K_MAX))
        
        print(f"  ρ_solvent = {rho_solvent:.1f} kg/m³")
        print(f"  μ = {mu*1000:.4f} mPa·s")
        print(f"  D_AB = {D_AB:.2e} m²/s")
        print(f"  Re = {Re:.4f}")
        print(f"  Sc = {Sc:.1f}")
        print(f"  Sh = {WF.CONSTANT} + {WF.COEFFICIENT}×Re^{WF.RE_EXPONENT}×Sc^{WF.SC_EXPONENT:.3f} = {Sh:.2f}")
        print(f"  k_L = {k_L:.2e} m/s")
        print(f"  a = 6(1-ε)/d_p = {a:.1f} m²/m³")
        print(f"  k_L×a = {kLa:.4f} s⁻¹ = {k_mt:.4f} min⁻¹")
        
        return k_mt
        
    except Exception as e:
        print(f"  Error in Wakao-Funazkri calculation: {str(e)}")
        print(f"  Falling back to empirical estimate: 0.05 min⁻¹")
        return 0.05


def calculate_effective_diffusivity(solute, solvent, temperature_k, pressure_bar, bed_porosity) -> float:
    """
    Calculate effective diffusivity using Wilke-Chang correlation and Bruggeman correction.
    
    Wilke-Chang (1955):
        D_AB = COEFFICIENT × √(φ·M_B) × T / (μ × V_A^VOL_EXP)  [cm²/s]
    
    Bruggeman correction for porous media:
        D_eff = D_AB × ε^EXPONENT
    
    Uses coefficients from centralized coefficients.py.
    
    Reference: 
        - Wilke, C.R. and Chang, P. (1955). AIChE Journal, 1(2), 264-270.
        - PDF spec Table 2: φ=1.0, M_B=58.12, V_A≈314 cm³/mol, μ≈0.20 mPa·s
    """
    MIN_VALUE = NumParams.MIN_VALUE
    print(f"\nCalculating effective diffusivity (Wilke-Chang + Bruggeman):")
    print(f"  Solute properties: {solute}")
    print(f"  Solvent properties: {solvent}")
    print(f"  Temperature: {temperature_k} K, Pressure: {pressure_bar} bar")
    print(f"  Bed porosity: {bed_porosity}%")
    
    # Solvent properties
    Mw_solvent = max(MIN_VALUE, solvent.get('molecular_weight', 58.12))
    
    # Association factor using WC coefficients
    phi = solvent.get('association_factor', WC.PHI_NONASSOCIATED)
    
    # Solute properties  
    Mw_solute = max(MIN_VALUE, solute.get('molecular_weight', 314.47))
    density_solute = max(MIN_VALUE, solute.get('density', 940.0))
    
    try:
        # Molar volume of solute at normal boiling point (cm³/mol)
        density_g_cm3 = density_solute / 1000.0
        Vm_solute = Mw_solute / density_g_cm3
        
        # Dynamic viscosity using ButaneRef coefficients
        # μ = μ_ref × exp(B × (1/T - 1/T_ref))
        mu = ButaneRef.MU_REF * math.exp(ButaneRef.VISCOSITY_B * (1.0/temperature_k - 1.0/ButaneRef.T_REF))
        mu = max(ButaneRef.MU_MIN, min(mu, ButaneRef.MU_MAX))
        
        # Wilke-Chang equation using WC coefficients
        # D_AB = COEFFICIENT × √(φ·M_B) × T / (μ × V_A^VOL_EXP)
        D_molecular_cm2s = WC.COEFFICIENT * math.sqrt(phi * Mw_solvent) * temperature_k / (mu * Vm_solute**WC.VOLUME_EXPONENT)
        
        # Convert from cm²/s to m²/s
        D_molecular = D_molecular_cm2s * 1e-4
        
        # Bruggeman correlation using Bruggeman coefficients
        # D_eff = D_AB × ε^EXPONENT
        epsilon = bed_porosity / 100.0  # Convert from percentage to fraction
        epsilon = max(0.1, min(epsilon, 0.9))
        
        D_eff = Bruggeman.effective_diffusivity(D_molecular, epsilon)
        D_eff = max(MIN_VALUE, D_eff)
        
        print(f"  φ (association factor) = {phi}")
        print(f"  Mw_solvent = {Mw_solvent} g/mol")
        print(f"  Mw_solute = {Mw_solute} g/mol")
        print(f"  density_solute = {density_solute} kg/m³")
        print(f"  Vm_solute = {Vm_solute:.2f} cm³/mol")
        print(f"  μ (viscosity) = {mu:.4f} mPa·s")
        print(f"  D_molecular = {D_molecular:.2e} m²/s")
        print(f"  ε (porosity fraction) = {epsilon:.3f}")
        print(f"  D_eff = D_AB × ε^{Bruggeman.EXPONENT} = {D_eff:.2e} m²/s")
        
        return D_eff
        
    except Exception as e:
        print(f"Error in diffusivity calculation: {str(e)}")
        # Fallback to PDF-specified value
        return 1.2e-9


def compute_solubility_limit_eos(solute_props, temperature_k, pressure_bar) -> float:
    """
    Compute the solubility limit of the solute in the solvent.
    
    Uses empirical correlation validated against experimental data:
        S_max = BASE_SOLUBILITY × exp(-0.5×((T-T_PEAK)/SIGMA_T)²) × P^PRESSURE_EXP
    
    Uses coefficients from centralized coefficients.py (EmpiricalSolubilityCoefficients).
    
    Reference: PDF spec - "Final solubility: Empirical: Smax = f(Tpeak = -20°C, P^0.8)"
    """
    if not all(k in solute_props for k in ["Tc", "Pc_bar", "acentric_factor"]):
        raise ValueError(f"Missing required properties in solute_props: {solute_props}")
    
    print(f"Properties received in EoS: {solute_props}")
    
    # Get saturation pressure from EoS (for thermodynamic consistency check)
    Psat = peng_robinson_sat_pressure(
        temperature_k,
        solute_props['Tc'],
        solute_props['Pc_bar'],
        solute_props['acentric_factor']
    )
    
    # Use empirical correlation with EmpSol coefficients
    # S_max = BASE_SOLUBILITY × exp(-0.5×((T-T_PEAK)/SIGMA_T)²) × P^PRESSURE_EXP
    
    # Gaussian-like temperature factor centered at T_PEAK
    temp_factor = math.exp(-0.5 * ((temperature_k - EmpSol.T_PEAK) / EmpSol.SIGMA_T)**2)
    
    # Pressure effect using PRESSURE_EXPONENT
    pressure_factor = pressure_bar ** EmpSol.PRESSURE_EXPONENT
    
    # Calculate final solubility
    solubility = EmpSol.BASE_SOLUBILITY * temp_factor * pressure_factor
    
    # Ensure reasonable bounds using EmpSol coefficients
    solubility = max(EmpSol.MIN_SOLUBILITY, min(solubility, EmpSol.MAX_SOLUBILITY))
    
    print(f"  Calculated solubility limit: {solubility:.1f} g/L")
    print(f"  T_peak = {EmpSol.T_PEAK} K, T_actual = {temperature_k} K")
    print(f"  (Base: {EmpSol.BASE_SOLUBILITY} g/L, Temp factor: {temp_factor:.3f}, Pressure factor (P^{EmpSol.PRESSURE_EXPONENT}): {pressure_factor:.3f})")
    
    return solubility


def calculate_acentric_factor(Tc: float, Pc: float, Psat_Tr: float) -> float:
    """Calculate acentric factor from critical properties and saturation pressure at Tr=0.7."""
    print(f"Calculating acentric factor:")
    print(f"  Tc = {Tc} K, Pc = {Pc} Pa, Psat_Tr = {Psat_Tr} Pa")
    # Compute reduced vapor pressure
    Pr_sat = Psat_Tr / Pc
    # Compute acentric factor
    omega = -math.log10(Pr_sat) - 1
    print(f"  Pr_sat = {Pr_sat}, omega = {omega}")
    return omega


def calculate_hansen_parameters(Hvap: float, Tboil: float, dipole_moment: float = None, hydrogen_bonds: bool = False) -> tuple:
    """Estimate Hansen solubility parameters from thermodynamic properties."""
    Hvap_J = Hvap * 1000
    Vm = 0.01 * Tboil + 7.0
    E_total = Hvap_J / Vm
    delta_total = math.sqrt(E_total)
    delta_d = 0.75 * delta_total
    delta_p = 0.15 * delta_total * (dipole_moment / 2.0) if dipole_moment else 0.1 * delta_total
    delta_h = 0.25 * delta_total if hydrogen_bonds else 0.05 * delta_total
    return (delta_d, delta_p, delta_h)


#############################################
# DATABASE INTEGRATION FUNCTIONS
#############################################

def run_thermo_calculations(simulation_run, compound, solute_props, solvent_props):
    """
    Run thermodynamic calculations and save the results to the database.
    
    Args:
        simulation_run: SimulationRun object
        compound: Compound object
        solute_props: Dictionary of solute properties
        solvent_props: Dictionary of solvent properties
        
    Returns:
        ThermoCalculationRecord object with calculation results
    """
    # Create or get the record
    record, created = ThermoCalculationRecord.objects.get_or_create(
        simulation_run=simulation_run,
        compound=compound,
        temperature_k=simulation_run.temperature,
        pressure_bar=simulation_run.pressure,
        defaults={
            'solute_properties': json.dumps(solute_props),
            'solvent_properties': json.dumps(solvent_props)
        }
    )
    
    # Store the properties used
    record.solute_properties = json.dumps(solute_props)
    record.solvent_properties = json.dumps(solvent_props)
    
    # Calculate saturation pressure
    try:
        sat_p = peng_robinson_sat_pressure(
            T=simulation_run.temperature,
            Tc=solute_props['Tc'],
            Pc=solute_props['Pc_bar'],
            omega=solute_props['acentric_factor'],
            initial_guess=None
        )
        record.saturation_pressure_bar = sat_p
    except Exception as e:
        logger.error(f"Error calculating saturation pressure: {e}")
    
    # Calculate mass transfer coefficient with plant material properties
    try:
        # Get plant material properties for Wakao-Funazkri correlation
        particle_size_m = (simulation_run.plant_material.particle_size or 0.5) * 1e-3
        bed_porosity_frac = (simulation_run.plant_material.bed_porosity or 40.0) / 100.0
        
        k_mt = calculate_mass_transfer_coefficient(
            solute=solute_props,
            solvent=solvent_props,
            temperature_k=simulation_run.temperature,
            pressure_bar=simulation_run.pressure,
            particle_diameter_m=particle_size_m,
            bed_porosity=bed_porosity_frac
        )
        record.mass_transfer_coefficient = k_mt
    except Exception as e:
        logger.error(f"Error calculating mass transfer coefficient: {e}")
    
    # Calculate effective diffusivity
    try:
        bed_porosity = simulation_run.plant_material.bed_porosity or 40.0
        d_eff = calculate_effective_diffusivity(
            solute=solute_props,
            solvent=solvent_props,
            temperature_k=simulation_run.temperature,
            pressure_bar=simulation_run.pressure,
            bed_porosity=bed_porosity
        )
        record.effective_diffusivity = d_eff
    except Exception as e:
        logger.error(f"Error calculating effective diffusivity: {e}")
    
    record.save()
    return record


def get_or_calculate_thermo_properties(simulation_run, compound, solute_props, solvent_props):
    """
    Get existing thermodynamic properties from database or calculate new ones.
    """
    # If simulation_run is None, just calculate without storing in database
    if simulation_run is None:
        # Direct calculation without database storage
        temperature_k = 298.15  # 25°C in Kelvin
        pressure_bar = 1.0      # 1 bar (atmospheric pressure)
        
        # Calculate mass transfer coefficient
        k_mt = calculate_mass_transfer_coefficient(
            solute=solute_props,
            solvent=solvent_props,
            temperature_k=temperature_k,
            pressure_bar=pressure_bar
        )
        
        # Calculate effective diffusivity
        bed_porosity = 40.0
        d_eff = calculate_effective_diffusivity(
            solute=solute_props,
            solvent=solvent_props,
            temperature_k=temperature_k,
            pressure_bar=pressure_bar,
            bed_porosity=bed_porosity
        )
        
        # Calculate saturation pressure if possible
        try:
            p_sat = peng_robinson_sat_pressure(
                T=temperature_k,
                Tc=solute_props.get('Tc', 500.0),
                Pc=solute_props.get('Pc_bar', 40.0),
                omega=solute_props.get('acentric_factor', 0.3)
            )
        except Exception as e:
            print(f"Error calculating saturation pressure: {e}")
            p_sat = None
        
        return {
            'saturation_pressure_bar': p_sat,
            'mass_transfer_coefficient': k_mt,
            'effective_diffusivity': d_eff
        }
    
    # Try to find existing record
    try:
        record = ThermoCalculationRecord.objects.get(
            simulation_run=simulation_run,
            compound=compound,
            temperature_k=simulation_run.temperature,
            pressure_bar=simulation_run.pressure
        )
        
        # If all fields are filled, return the existing record
        if (record.saturation_pressure_bar is not None and 
            record.mass_transfer_coefficient is not None and
            record.effective_diffusivity is not None):
            
            return {
                'saturation_pressure_bar': record.saturation_pressure_bar,
                'mass_transfer_coefficient': record.mass_transfer_coefficient,
                'effective_diffusivity': record.effective_diffusivity
            }
    except:
        # Create a new record if one doesn't exist
        record = ThermoCalculationRecord(
            simulation_run=simulation_run,
            compound=compound,
            temperature_k=simulation_run.temperature,
            pressure_bar=simulation_run.pressure,
            solute_properties=json.dumps(solute_props),
            solvent_properties=json.dumps(solvent_props)
        )
    
    # Run calculations and update the record
    return run_thermo_calculations(simulation_run, compound, solute_props, solvent_props)


#############################################
# DEBUG UTILITIES
#############################################

def debug_compound_properties(compound_name=None):
    """
    Debug function to retrieve and display compound properties.
    Can be used to check what properties are available for a specific compound
    or to list all available compounds in the COMPOUND_PROPERTIES dictionary.
    
    Args:
        compound_name: Optional name of compound to debug. If None, lists all available compounds.
        
    Returns:
        Dictionary with compound properties or list of available compounds
    """
    if compound_name is None:
        # Return list of all available compounds
        return {
            "available_compounds": list(COMPOUND_PROPERTIES.keys()),
            "required_properties": REQUIRED_PROPERTIES
        }
    
    # Check if compound exists in our centralized properties
    if compound_name in COMPOUND_PROPERTIES:
        return {
            "compound": compound_name,
            "properties": COMPOUND_PROPERTIES[compound_name],
            "source": "centralized_properties"
        }
    
    # Try to find compound in database
    try:
        from django.apps import apps
        Compound = apps.get_model('digital_twin', 'Compound')
        db_compounds = Compound.objects.filter(name__icontains=compound_name)
        
        if db_compounds.exists():
            compound = db_compounds.first()
            props = get_compound_props(compound)
            return {
                "compound": compound.name,
                "properties": props,
                "source": "database",
                "compound_id": compound.id
            }
        
        return {"error": f"Compound '{compound_name}' not found in centralized properties or database"}
    except Exception as e:
        return {"error": f"Error retrieving compound: {str(e)}"}


def debug_model_coefficients():
    """
    Debug function to display all model coefficients currently in use.
    Useful for verifying environment variable overrides are working.
    """
    from .coefficients import get_all_coefficients
    return get_all_coefficients()
