# Chemical Extraction Digital Twin

A sophisticated digital twin application for modeling multi-solute chemical extraction processes, combining thermodynamic principles with mass transfer kinetics to provide accurate extraction predictions.

## Core Features

- **Thermodynamic Modeling**
  - Dual EOS: Peng-Robinson (heavy components) + Soave-Redlich-Kwong (light hydrocarbons)
  - Hansen solubility parameter calculations
  - Wakao-Funazkri mass transfer correlation
  - Wilke-Chang molecular diffusivity with Bruggeman correction

- **Extraction Simulation**
  - Multi-solute extraction curves
  - Two-phase kinetics (fast surface + slow diffusion)
  - Real-time efficiency calculations
  - Process visualization and analysis

- **Interactive Interface**
  - Parameter input and validation
  - Real-time visualization of extraction curves
  - Process flow diagrams
  - Performance metrics dashboard

## Project Goal

The primary objective of this Digital Twin is to create a predictive extraction model that:

- Takes user inputs (biomass properties, solvent selection, operating conditions)
- Simulates solubility and extraction dynamics based on thermodynamic and kinetic models
- Calculates expected extracted yield and compares it to the theoretical maximum
- Provides process insights for optimizing efficiency and improving extraction parameters

## Mathematical Framework

Our simulation integrates **thermodynamic solubility limits, mass transfer kinetics, and efficiency factors** to estimate **solute dissolution over time** based on the system's **temperature, pressure, solvent choice, and plant material properties**.

### **1. Thermodynamic Solubility Model**
The **Peng-Robinson Equation of State (EOS)** computes the **saturation pressure (Psat)** of each solute, determining the **maximum solubility**:

```math
P_{sat} = f(T, T_c, P_c, \omega)
```

Where:
- T = System temperature (K)
- T<sub>c</sub> = Critical temperature of solute (K)
- P<sub>c</sub> = Critical pressure of solute (bar)
- ω = Acentric factor (dimensionless)

The **solubility limit (C<sub>max</sub>)** is estimated using:

```math
C_{max} = A \cdot P_{sat}
```

### **2. Mass Transfer Model**
Mass transfer follows a **first-order rate equation**:

```math
\frac{dC}{dt} = k_{eff} (C_{eq} - C)
```

Where:
- C = Current solute concentration in solvent (g/L)
- C<sub>eq</sub> = Equilibrium solute concentration (g/L), constrained by C<sub>max</sub>
- k<sub>eff</sub> = Effective mass transfer coefficient (min<sup>-1</sup>)

The solution provides:

```math
C(t) = C_{eq} \left(1 - e^{-k_{eff} t}\right)
```

The mass transfer coefficient k<sub>eff</sub> is dynamically computed as:

```math
k_{eff} = k_0 \cdot \left( \frac{T}{T_{ref}} \right)^{0.5} \cdot \left(1 - \frac{|ω_{solute} - ω_{solvent}|}{2} \right)
```

### **3. Extraction Efficiency Factor**

To account for solvent saturation and incomplete extraction, an efficiency function is applied:

```math
η = min(η_{kinetic}, η_{solvent})
```

Where:

#### Kinetics-based efficiency (exponential decay model):

```math
η_{kinetic} = η_{max} (1 - e^{-k_{eff}t}) \left(\frac{S}{S_{opt}}\right)^α
```

- η<sub>max</sub> = 0.95 (ideal max efficiency)
- S = Solvent-to-feed ratio (mL/g)
- S<sub>opt</sub> = Optimal solvent-to-feed ratio (experimentally determined)
- α = Empirical factor (typically 1.0)

#### Solvent saturation efficiency:

```math
η_{solvent} = \frac{C_{max} \cdot V_{solvent}}{M_{theoretical}}
```

- V<sub>solvent</sub> = Total solvent volume (L)
- M<sub>theoretical</sub> = Maximum theoretical extractable mass (g)

Finally, the actual extracted mass is computed as:

```math
M_{extracted} = η \cdot M_{theoretical}
```

## How It Works

### **User Inputs the Extraction Parameters**

The user provides:

- **Biomass Composition**
  - Total plant mass (e.g., 100g)
  - Chemical composition (% of compounds)
  - Density & pore structure & partical size 
- **Solvent Properties**
  - Solvent type (C, D, etc.)
  
- **Operating Conditions**
  - Temperature, pressure, flow rate, extraction time
  - Mixing/agitation parameters

  
### **Extraction Model Simulation**

The backend processes the input using:

- **Solubility Estimation**
  - Thermodynamic models (Peng-Robinson EOS, Hansen Solubility Parameters)
  - Solvent-solute interaction equations
- **Mass Transfer & Kinetics**
  - First-order kinetic models for diffusion & dissolution
  - Effective diffusivity modeling
  - Process efficiency calculations
- **Process Yield Estimation**
  - Extraction efficiency calculation
  - Adjustments for losses (solvent saturation, incomplete diffusion)

### **Output & Optimization Insights**

The simulation provides:

- Estimated extraction quantity for each compound (grams of A, B, etc.)
- Extraction efficiency relative to the theoretical max
- Recommendations for process improvements (e.g., solvent choice, temp/pressure changes)

---

## Open Source Configuration

This project is designed to be fully configurable for open source use. All thermodynamic model coefficients and compound properties can be customized via environment variables without modifying source code.

### Architecture Overview

The thermodynamic calculations are organized into modular components:

```
backend/digital_twin/calculations/
├── coefficients.py        # Centralized model coefficients (env-configurable)
├── compound_properties.py # Compound database with env overrides
├── thermo_calcs.py        # Core thermodynamic calculations
├── extraction_model.py    # Extraction simulation engine
└── runner.py              # Simulation orchestration
```

### Environment Variable Configuration

1. **Copy the example configuration:**
   ```bash
   cp backend/env.example.txt backend/.env
   ```

2. **Edit `.env` with your values** (all values have sensible defaults)

3. **Key configuration categories:**

#### Equation of State Coefficients

| Variable | Default | Description |
|----------|---------|-------------|
| `PR_OMEGA_A` | 0.45724 | Peng-Robinson 'a' coefficient |
| `PR_OMEGA_B` | 0.07780 | Peng-Robinson 'b' coefficient |
| `PR_KAPPA_0` | 0.37464 | PR kappa correlation constant |
| `SRK_OMEGA_A` | 0.42747 | Soave-Redlich-Kwong 'a' coefficient |
| `SRK_OMEGA_B` | 0.08664 | Soave-Redlich-Kwong 'b' coefficient |

#### Mass Transfer Correlations

| Variable | Default | Description |
|----------|---------|-------------|
| `WILKE_CHANG_COEFF` | 7.4e-8 | Wilke-Chang diffusivity coefficient |
| `WAKAO_CONSTANT` | 2.0 | Wakao-Funazkri Sherwood constant |
| `WAKAO_COEFF` | 1.1 | Wakao-Funazkri coefficient |
| `BRUGGEMAN_EXP` | 1.5 | Bruggeman tortuosity exponent |

#### Empirical Solubility Model

| Variable | Default | Description |
|----------|---------|-------------|
| `SOLUBILITY_BASE` | 300.0 | Base solubility at reference conditions (g/L) |
| `SOLUBILITY_T_PEAK` | 253.15 | Optimal extraction temperature (K) |
| `SOLUBILITY_P_EXP` | 0.8 | Pressure exponent for solubility |

#### Compound Property Overrides

Override any compound property using the format:
```
COMPOUND_<NAME>_<PROPERTY>=<VALUE>
```

Examples:
```bash
COMPOUND_THC_TC=1074.44
COMPOUND_THC_PC_BAR=16.657
COMPOUND_BUTANE_DENSITY=573.0
```

### Debugging Configuration

To verify your configuration is loaded correctly:

```python
from digital_twin.calculations.coefficients import get_all_coefficients, print_coefficients

# Print all current coefficients
print_coefficients()

# Or get as dictionary
coeffs = get_all_coefficients()
```

Enable debug mode in `.env`:
```
THERMO_DEBUG=True
```

### Extending the Model

#### Adding New Compounds

1. Add default properties to `compound_properties.py`:
   ```python
   _NEW_COMPOUND_DEFAULTS = {
       "Tc": 500.0,
       "Pc_bar": 40.0,
       "acentric_factor": 0.3,
       "molecular_weight": 150.0,
       "density": 850.0,
       "Tboil": 400.0,
       "chemical_class": "other"
   }
   ```

2. Register in the `COMPOUND_PROPERTIES` dictionary:
   ```python
   COMPOUND_PROPERTIES["new_compound"] = _build_compound_properties(
       "new_compound", 
       _NEW_COMPOUND_DEFAULTS
   )
   ```

#### Adding New Correlations

1. Add coefficient class to `coefficients.py`:
   ```python
   class NewCorrelationCoefficients:
       PARAM_A: float = _get_env_float('NEW_CORR_A', 1.0)
       PARAM_B: float = _get_env_float('NEW_CORR_B', 2.0)
   ```

2. Import and use in `thermo_calcs.py`

---

## **Getting Started**

### **Prerequisites**
- Docker installed
- (Optional) Python 3.10+ for local development

### **Run with Docker**
```bash
docker-compose up
```

### **Run Locally (Development)**

1. **Backend setup:**
   ```bash
   cd backend
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # Linux/Mac
   pip install -r requirements.txt
   cp env.example.txt .env  # Configure as needed
   python manage.py migrate
   python manage.py runserver
   ```

2. **Frontend setup:**
   ```bash
   cd frontend
   npm install
   npm start
   ```

### **Access the Application**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000

### Hosted Version

Coming soon! The application will be available online at a public URL.

## Technology Stack

- **Frontend**: React.js with TypeScript
- **Backend**: Django with Django REST Framework
- **Database**: SQLite (development), PostgreSQL (production)
- **Containerization**: Docker

## Scientific References

The thermodynamic models implemented in this project are based on established literature:

1. **Peng-Robinson EOS**: Peng, D.-Y. and Robinson, D.B. (1976). "A New Two-Constant Equation of State." *Ind. Eng. Chem. Fundam.*, 15(1), 59-64.

2. **Soave-Redlich-Kwong EOS**: Soave, G. (1972). "Equilibrium constants from a modified Redlich-Kwong equation of state." *Chemical Engineering Science*, 27(6), 1197-1203.

3. **Wilke-Chang Diffusivity**: Wilke, C.R. and Chang, P. (1955). "Correlation of Diffusion Coefficients in Dilute Solutions." *AIChE Journal*, 1(2), 264-270.

4. **Wakao-Funazkri Correlation**: Wakao, N. and Funazkri, T. (1978). "Effect of fluid dispersion coefficients on particle-to-fluid mass transfer coefficients in packed beds." *Chem. Eng. Sci.*, 33(10), 1375-1384.

5. **Hansen Solubility Parameters**: Hansen, C.M. (2007). *Hansen Solubility Parameters: A User's Handbook*, 2nd ed. CRC Press.

## License

This project is open source. See LICENSE file for details.

## Contributing

Contributions are welcome! Please read our contributing guidelines before submitting pull requests.
