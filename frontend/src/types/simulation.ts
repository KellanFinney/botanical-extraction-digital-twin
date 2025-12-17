export interface Compound {
    id: number;
    name: string;
    compound_type: string;
    chemical_class: string;
    // Add other properties as needed
}

export interface Solute {
    id: number;
    concentration: number;
}

export interface SimulationParameters {
    plant_material: {
        strain: string;
        mass: number;
        particle_size: number;
        bed_porosity: number;
        effective_diffusivity: number;
        cannabinoid_percentage: number;
    };
    solvent_id: number;
    solvent_volume: number;
    temperature: number;
    pressure: number;
    duration: number;
    time_step: number;
    solutes: Solute[];
    // Add other parameters as needed
}

export interface SimulationResponse {
    run_id: number;
    result: {
        time_points: number[];
        mass_extracted_g: number[];
        concentration_g_l: number[];
        efficiency_pct: number[];
        k_eff: number;
        solubility_limit: number;
    };
    error?: string;
}

export interface TimeSeriesPoint {
  time: number;
  mass: number;
  efficiency: number;
}

export interface SimulationResultData {
  time_series: TimeSeriesPoint[];
  cannabinoid_yield: number;
  cannabinoid_percentage: number;
  terpene_yield: number;
  terpene_percentage: number;
  raffinate_mass: number;
  raffinate_percentage: number;
  total_input_mass?: number;
}
