"""
Thermodynamic Model Coefficients and Constants

This module centralizes all equation of state (EOS) coefficients, correlation parameters,
and empirical constants used in the extraction simulation. Values can be overridden
via environment variables for proprietary/optimized implementations.

References:
-----------
- Peng, D.-Y. and Robinson, D.B. (1976). Ind. Eng. Chem. Fundam., 15(1), 59-64.
- Soave, G. (1972). Chem. Eng. Sci., 27(6), 1197-1203.
- Wilke, C.R. and Chang, P. (1955). AIChE Journal, 1(2), 264-270.
- Wakao, N. and Funazkri, T. (1978). Chem. Eng. Sci., 33(10), 1375-1384.

For proprietary implementations, set environment variables to override defaults.
See .env.example for configuration options.
"""

import os
from typing import Dict, Any


def _get_env_float(key: str, default: float) -> float:
    """Get float value from environment variable or use default."""
    value = os.environ.get(key)
    if value is not None:
        try:
            return float(value)
        except ValueError:
            pass
    return default


def _get_env_bool(key: str, default: bool) -> bool:
    """Get boolean value from environment variable or use default."""
    value = os.environ.get(key)
    if value is not None:
        return value.lower() in ('true', '1', 'yes')
    return default


# =============================================================================
# UNIVERSAL CONSTANTS
# =============================================================================

# Universal gas constant (SI units: J/mol·K)
R_GAS = 8.314462618


# =============================================================================
# PENG-ROBINSON EQUATION OF STATE COEFFICIENTS
# =============================================================================
# P = RT/(V-b) - a(T)/(V(V+b) + b(V-b))
# Reference: Peng & Robinson (1976)

class PengRobinsonCoefficients:
    """
    Peng-Robinson EOS parameters.
    
    The PR EOS is more accurate near the critical point and for heavier
    pseudo-components like cannabinoids and terpenes.
    """
    # Critical parameter coefficients
    # a_c = OMEGA_A * R² * Tc² / Pc
    OMEGA_A: float = _get_env_float('PR_OMEGA_A', 0.45724)
    
    # b = OMEGA_B * R * Tc / Pc
    OMEGA_B: float = _get_env_float('PR_OMEGA_B', 0.07780)
    
    # Temperature-dependent alpha function: α(T) = [1 + κ(1 - √Tr)]²
    # κ = KAPPA_0 + KAPPA_1*ω - KAPPA_2*ω²
    KAPPA_0: float = _get_env_float('PR_KAPPA_0', 0.37464)
    KAPPA_1: float = _get_env_float('PR_KAPPA_1', 1.54226)
    KAPPA_2: float = _get_env_float('PR_KAPPA_2', 0.26992)
    
    @classmethod
    def get_kappa(cls, omega: float) -> float:
        """Calculate κ for the alpha function given acentric factor ω."""
        return cls.KAPPA_0 + cls.KAPPA_1 * omega - cls.KAPPA_2 * (omega ** 2)
    
    @classmethod
    def to_dict(cls) -> Dict[str, float]:
        """Export coefficients as dictionary."""
        return {
            'omega_a': cls.OMEGA_A,
            'omega_b': cls.OMEGA_B,
            'kappa_0': cls.KAPPA_0,
            'kappa_1': cls.KAPPA_1,
            'kappa_2': cls.KAPPA_2,
        }


# =============================================================================
# SOAVE-REDLICH-KWONG EQUATION OF STATE COEFFICIENTS
# =============================================================================
# P = RT/(V-b) - a(T)/(V(V+b))
# Reference: Soave (1972)

class SoaveRedlichKwongCoefficients:
    """
    Soave-Redlich-Kwong EOS parameters.
    
    SRK often gives better vapor pressures for light hydrocarbons
    like butane and propane (the primary extraction solvents).
    """
    # Critical parameter coefficients
    # a_c = OMEGA_A * R² * Tc² / Pc
    OMEGA_A: float = _get_env_float('SRK_OMEGA_A', 0.42747)
    
    # b = OMEGA_B * R * Tc / Pc
    OMEGA_B: float = _get_env_float('SRK_OMEGA_B', 0.08664)
    
    # Temperature-dependent alpha function: α(T) = [1 + m(1 - √Tr)]²
    # m = M_0 + M_1*ω - M_2*ω²
    M_0: float = _get_env_float('SRK_M_0', 0.48508)
    M_1: float = _get_env_float('SRK_M_1', 1.55171)
    M_2: float = _get_env_float('SRK_M_2', 0.15613)
    
    @classmethod
    def get_m(cls, omega: float) -> float:
        """Calculate m for the alpha function given acentric factor ω."""
        return cls.M_0 + cls.M_1 * omega - cls.M_2 * (omega ** 2)
    
    @classmethod
    def to_dict(cls) -> Dict[str, float]:
        """Export coefficients as dictionary."""
        return {
            'omega_a': cls.OMEGA_A,
            'omega_b': cls.OMEGA_B,
            'm_0': cls.M_0,
            'm_1': cls.M_1,
            'm_2': cls.M_2,
        }


# =============================================================================
# WILKE-CHANG DIFFUSIVITY CORRELATION
# =============================================================================
# D_AB = COEFFICIENT * √(φ·M_B) * T / (μ * V_A^0.6)  [cm²/s]
# Reference: Wilke & Chang (1955)

class WilkeChangCoefficients:
    """
    Wilke-Chang correlation parameters for molecular diffusivity.
    
    D_AB = COEFFICIENT * √(φ·M_B) * T / (μ * V_A^0.6)
    
    Where:
        φ = association factor (1.0 for non-associated solvents like butane)
        M_B = molecular weight of solvent [g/mol]
        T = temperature [K]
        μ = viscosity [cP]
        V_A = molar volume of solute at boiling point [cm³/mol]
    """
    # Primary correlation coefficient (literature: 7.4×10⁻⁸)
    COEFFICIENT: float = _get_env_float('WILKE_CHANG_COEFF', 7.4e-8)
    
    # Molar volume exponent
    VOLUME_EXPONENT: float = _get_env_float('WILKE_CHANG_VOL_EXP', 0.6)
    
    # Association factors for common solvents
    PHI_NONASSOCIATED: float = 1.0   # Butane, propane, alkanes
    PHI_WATER: float = 2.6
    PHI_METHANOL: float = 1.9
    PHI_ETHANOL: float = 1.5
    
    @classmethod
    def get_association_factor(cls, solvent_name: str) -> float:
        """Get association factor for a given solvent."""
        factors = {
            'water': cls.PHI_WATER,
            'methanol': cls.PHI_METHANOL,
            'ethanol': cls.PHI_ETHANOL,
            'butane': cls.PHI_NONASSOCIATED,
            'propane': cls.PHI_NONASSOCIATED,
        }
        return factors.get(solvent_name.lower(), cls.PHI_NONASSOCIATED)
    
    @classmethod
    def to_dict(cls) -> Dict[str, float]:
        """Export coefficients as dictionary."""
        return {
            'coefficient': cls.COEFFICIENT,
            'volume_exponent': cls.VOLUME_EXPONENT,
            'phi_nonassociated': cls.PHI_NONASSOCIATED,
            'phi_water': cls.PHI_WATER,
            'phi_methanol': cls.PHI_METHANOL,
            'phi_ethanol': cls.PHI_ETHANOL,
        }


# =============================================================================
# WAKAO-FUNAZKRI MASS TRANSFER CORRELATION
# =============================================================================
# Sh = k_L × d_p / D_AB = A + B × Re^C × Sc^D
# Reference: Wakao & Funazkri (1978)

class WakaoFunazkriCoefficients:
    """
    Wakao-Funazkri correlation for mass transfer in packed beds.
    
    Sh = CONSTANT + COEFFICIENT × Re^RE_EXPONENT × Sc^SC_EXPONENT
    
    Standard form: Sh = 2 + 1.1 × Re^0.6 × Sc^(1/3)
    """
    # Sherwood number constant term
    CONSTANT: float = _get_env_float('WAKAO_CONSTANT', 2.0)
    
    # Sherwood number coefficient
    COEFFICIENT: float = _get_env_float('WAKAO_COEFF', 1.1)
    
    # Reynolds number exponent
    RE_EXPONENT: float = _get_env_float('WAKAO_RE_EXP', 0.6)
    
    # Schmidt number exponent (typically 1/3)
    SC_EXPONENT: float = _get_env_float('WAKAO_SC_EXP', 1.0 / 3.0)
    
    @classmethod
    def sherwood(cls, Re: float, Sc: float) -> float:
        """Calculate Sherwood number from Re and Sc."""
        return cls.CONSTANT + cls.COEFFICIENT * (Re ** cls.RE_EXPONENT) * (Sc ** cls.SC_EXPONENT)
    
    @classmethod
    def to_dict(cls) -> Dict[str, float]:
        """Export coefficients as dictionary."""
        return {
            'constant': cls.CONSTANT,
            'coefficient': cls.COEFFICIENT,
            're_exponent': cls.RE_EXPONENT,
            'sc_exponent': cls.SC_EXPONENT,
        }


# =============================================================================
# BRUGGEMAN EFFECTIVE DIFFUSIVITY CORRELATION
# =============================================================================
# D_eff = D_AB × ε^EXPONENT

class BruggemanCoefficients:
    """
    Bruggeman correlation for effective diffusivity in porous media.
    
    D_eff = D_AB × ε^EXPONENT
    
    Standard form uses exponent = 1.5
    """
    EXPONENT: float = _get_env_float('BRUGGEMAN_EXP', 1.5)
    
    @classmethod
    def effective_diffusivity(cls, D_molecular: float, porosity: float) -> float:
        """Calculate effective diffusivity from molecular diffusivity and porosity."""
        return D_molecular * (porosity ** cls.EXPONENT)
    
    @classmethod
    def to_dict(cls) -> Dict[str, float]:
        """Export coefficients as dictionary."""
        return {'exponent': cls.EXPONENT}


# =============================================================================
# HANSEN SOLUBILITY PARAMETERS
# =============================================================================

class HansenSolubilityCoefficients:
    """
    Hansen Solubility Parameters (HSP) calculation coefficients.
    
    Ra = √[4(δD2-δD1)² + (δP2-δP1)² + (δH2-δH1)²]
    
    Solubility when Ra < R0 (interaction radius)
    """
    # Factor for dispersive term in Ra calculation
    DISPERSIVE_FACTOR: float = _get_env_float('HSP_DISPERSIVE_FACTOR', 4.0)
    
    # Typical interaction radius for oils in butane (MPa^1/2)
    R0_DEFAULT: float = _get_env_float('HSP_R0_DEFAULT', 8.0)
    
    # Temperature correction factor
    TEMP_CORRECTION_FACTOR: float = _get_env_float('HSP_TEMP_FACTOR', -0.005)
    
    # Reference temperature for HSP (K)
    T_REF: float = _get_env_float('HSP_T_REF', 298.15)
    
    @classmethod
    def to_dict(cls) -> Dict[str, float]:
        """Export coefficients as dictionary."""
        return {
            'dispersive_factor': cls.DISPERSIVE_FACTOR,
            'r0_default': cls.R0_DEFAULT,
            'temp_correction_factor': cls.TEMP_CORRECTION_FACTOR,
            't_ref': cls.T_REF,
        }


# =============================================================================
# EMPIRICAL SOLUBILITY MODEL PARAMETERS
# =============================================================================
# S_max = f(T_peak, P^PRESSURE_EXPONENT)

class EmpiricalSolubilityCoefficients:
    """
    Empirical solubility model parameters for cannabinoids in butane.
    
    S_max = BASE_SOLUBILITY × exp(-0.5×((T-T_PEAK)/SIGMA_T)²) × P^PRESSURE_EXPONENT
    
    These values are typically calibrated against experimental data.
    Override via environment variables for proprietary implementations.
    """
    # Base solubility at reference conditions [g/L]
    BASE_SOLUBILITY: float = _get_env_float('SOLUBILITY_BASE', 300.0)
    
    # Optimal temperature for butane extraction [K] (-20°C)
    T_PEAK: float = _get_env_float('SOLUBILITY_T_PEAK', 253.15)
    
    # Temperature width parameter [K]
    SIGMA_T: float = _get_env_float('SOLUBILITY_SIGMA_T', 30.0)
    
    # Pressure exponent for solubility enhancement
    PRESSURE_EXPONENT: float = _get_env_float('SOLUBILITY_P_EXP', 0.8)
    
    # Solubility bounds [g/L]
    MIN_SOLUBILITY: float = _get_env_float('SOLUBILITY_MIN', 50.0)
    MAX_SOLUBILITY: float = _get_env_float('SOLUBILITY_MAX', 800.0)
    
    @classmethod
    def to_dict(cls) -> Dict[str, float]:
        """Export coefficients as dictionary."""
        return {
            'base_solubility': cls.BASE_SOLUBILITY,
            't_peak': cls.T_PEAK,
            'sigma_t': cls.SIGMA_T,
            'pressure_exponent': cls.PRESSURE_EXPONENT,
            'min_solubility': cls.MIN_SOLUBILITY,
            'max_solubility': cls.MAX_SOLUBILITY,
        }


# =============================================================================
# REFERENCE SOLVENT PROPERTIES (Liquid Butane)
# =============================================================================

class ButaneReferenceProperties:
    """
    Reference properties for liquid butane at standard extraction conditions.
    From NIST REFPROP data.
    """
    # Reference temperature [K] (-20°C)
    T_REF: float = _get_env_float('BUTANE_T_REF', 253.15)
    
    # Reference density [kg/m³] at -20°C
    RHO_REF: float = _get_env_float('BUTANE_RHO_REF', 580.0)
    
    # Reference viscosity [mPa·s] at -20°C, 80 bar
    MU_REF: float = _get_env_float('BUTANE_MU_REF', 0.20)
    
    # Viscosity temperature coefficient (Andrade-type)
    VISCOSITY_B: float = _get_env_float('BUTANE_VISC_B', 500.0)
    
    # Density bounds [kg/m³]
    RHO_MIN: float = _get_env_float('BUTANE_RHO_MIN', 400.0)
    RHO_MAX: float = _get_env_float('BUTANE_RHO_MAX', 650.0)
    
    # Viscosity bounds [mPa·s]
    MU_MIN: float = _get_env_float('BUTANE_MU_MIN', 0.05)
    MU_MAX: float = _get_env_float('BUTANE_MU_MAX', 1.0)
    
    @classmethod
    def to_dict(cls) -> Dict[str, float]:
        """Export properties as dictionary."""
        return {
            't_ref': cls.T_REF,
            'rho_ref': cls.RHO_REF,
            'mu_ref': cls.MU_REF,
            'viscosity_b': cls.VISCOSITY_B,
            'rho_min': cls.RHO_MIN,
            'rho_max': cls.RHO_MAX,
            'mu_min': cls.MU_MIN,
            'mu_max': cls.MU_MAX,
        }


# =============================================================================
# MASS TRANSFER MODEL PARAMETERS
# =============================================================================

class MassTransferParameters:
    """
    Parameters for the two-phase mass transfer kinetics model.
    
    dm/dt = k(t) × A × ΔC with saturation cap
    """
    # Fast extraction phase multiplier
    FAST_FACTOR: float = _get_env_float('MT_FAST_FACTOR', 10.0)
    
    # Slow diffusion phase multiplier
    SLOW_FACTOR: float = _get_env_float('MT_SLOW_FACTOR', 0.5)
    
    # Transition point (fraction extracted when switching from fast to slow)
    TRANSITION_POINT: float = _get_env_float('MT_TRANSITION', 0.3)
    
    # Mass transfer coefficient bounds [min⁻¹]
    K_MIN: float = _get_env_float('MT_K_MIN', 0.01)
    K_MAX: float = _get_env_float('MT_K_MAX', 0.5)
    
    # Default superficial velocity [m/s]
    DEFAULT_VELOCITY: float = _get_env_float('MT_DEFAULT_VEL', 0.001)
    
    # Pressure correction exponent
    PRESSURE_CORRECTION_EXP: float = _get_env_float('MT_P_CORR_EXP', 0.1)
    
    @classmethod
    def to_dict(cls) -> Dict[str, float]:
        """Export parameters as dictionary."""
        return {
            'fast_factor': cls.FAST_FACTOR,
            'slow_factor': cls.SLOW_FACTOR,
            'transition_point': cls.TRANSITION_POINT,
            'k_min': cls.K_MIN,
            'k_max': cls.K_MAX,
            'default_velocity': cls.DEFAULT_VELOCITY,
            'pressure_correction_exp': cls.PRESSURE_CORRECTION_EXP,
        }


# =============================================================================
# NUMERICAL SOLVER PARAMETERS
# =============================================================================

class NumericalParameters:
    """
    Parameters for numerical solvers (Newton-Raphson, root finding, etc.)
    """
    # Minimum value to prevent division by zero
    MIN_VALUE: float = 1e-12
    
    # Maximum iterations for Newton-Raphson
    MAX_ITERATIONS: int = int(_get_env_float('SOLVER_MAX_ITER', 50))
    
    # Convergence tolerance
    TOLERANCE: float = _get_env_float('SOLVER_TOLERANCE', 1e-6)
    
    # Pressure safety factor (don't exceed this fraction of Pc)
    PRESSURE_SAFETY: float = _get_env_float('SOLVER_P_SAFETY', 0.999)
    
    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Export parameters as dictionary."""
        return {
            'min_value': cls.MIN_VALUE,
            'max_iterations': cls.MAX_ITERATIONS,
            'tolerance': cls.TOLERANCE,
            'pressure_safety': cls.PRESSURE_SAFETY,
        }


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def get_all_coefficients() -> Dict[str, Dict[str, Any]]:
    """
    Get all coefficients and parameters as a nested dictionary.
    Useful for debugging and configuration export.
    """
    return {
        'peng_robinson': PengRobinsonCoefficients.to_dict(),
        'srk': SoaveRedlichKwongCoefficients.to_dict(),
        'wilke_chang': WilkeChangCoefficients.to_dict(),
        'wakao_funazkri': WakaoFunazkriCoefficients.to_dict(),
        'bruggeman': BruggemanCoefficients.to_dict(),
        'hansen': HansenSolubilityCoefficients.to_dict(),
        'empirical_solubility': EmpiricalSolubilityCoefficients.to_dict(),
        'butane_reference': ButaneReferenceProperties.to_dict(),
        'mass_transfer': MassTransferParameters.to_dict(),
        'numerical': NumericalParameters.to_dict(),
    }


def print_coefficients():
    """Print all coefficients for debugging purposes."""
    import json
    print("\n" + "=" * 60)
    print("DIGITAL TWIN MODEL COEFFICIENTS")
    print("=" * 60)
    print(json.dumps(get_all_coefficients(), indent=2))
    print("=" * 60 + "\n")


# Alias for backward compatibility
PR = PengRobinsonCoefficients
SRK = SoaveRedlichKwongCoefficients
WC = WilkeChangCoefficients
WF = WakaoFunazkriCoefficients

