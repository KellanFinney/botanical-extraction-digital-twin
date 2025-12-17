import React, { useState, useEffect } from 'react';
import { 
  Box, TextField, Button, Select, MenuItem, FormControl, InputLabel, 
  Grid, Typography, IconButton, Divider, Paper
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import DeleteIcon from '@mui/icons-material/Delete';
import { apiClient } from '../../services/api';
import { SimulationParameters } from '../../types/simulation';
import { Compound } from '../../types/simulation';
import { useNavigate } from 'react-router-dom';

interface ExtractionFormProps {
  onSimulationRun: (parameters: SimulationParameters) => Promise<void>;
  isLoading?: boolean;
}

const ExtractionForm: React.FC<ExtractionFormProps> = ({ onSimulationRun, isLoading = false }) => {
  // Basic parameters
  const [plantMass, setPlantMass] = useState(5000);
  const [solventVolume, setSolventVolume] = useState(50.0);
  const [temperature, setTemperature] = useState(-40.0);
  const [pressure, setPressure] = useState(3.7);
  const [duration, setDuration] = useState(10);
  const [timeStep, setTimeStep] = useState(0.5);
  const [particleSize, setParticleSize] = useState(12);
  const [bedPorosity, setBedPorosity] = useState(0.4);
  const [diffusivity, setDiffusivity] = useState(0.000000001);
  
  // Compound selection
  const [selectedSolvent, setSelectedSolvent] = useState<number | null>(null);
  const [solutes, setSolutes] = useState<Compound[]>([]);
  const [solvents, setSolvents] = useState<Compound[]>([]);
  const [selectedSolutes, setSelectedSolutes] = useState<{ id: number; concentration: number }[]>([
    { id: 0, concentration: 0 },
  ]);
  const [showSolutes, setShowSolutes] = useState(true);

  const navigate = useNavigate();

  useEffect(() => {
    console.log('Fetching compounds...');
    apiClient.getCompounds().then((response) => {
      console.log('API Response:', response);
      console.log('Response compounds:', response.compounds);
      
      const filteredSolutes = response.compounds.filter((c: Compound) => ['solute', 'both'].includes(c.compound_type));
      const filteredSolvents = response.compounds.filter((c: Compound) => ['solvent', 'both'].includes(c.compound_type));
      
      console.log('Filtered solutes:', filteredSolutes);
      console.log('Filtered solvents:', filteredSolvents);
      
      setSolutes(filteredSolutes);
      setSolvents(filteredSolvents);
      
      console.log('State updated - compounds should appear in dropdowns');
    }).catch(error => {
      console.error('Error fetching compounds:', error);
      // Add detailed error logging
      if (error.response) {
        console.error('Error response:', error.response.data);
        console.error('Status:', error.response.status);
      } else if (error.request) {
        console.error('No response received:', error.request);
      } else {
        console.error('Error message:', error.message);
      }
    });
  }, []);

  const handleAddSolute = () => {
    setSelectedSolutes([...selectedSolutes, { id: 0, concentration: 0 }]);
  };

  const handleRemoveSolute = (index: number) => {
    const newSolutes = [...selectedSolutes];
    newSolutes.splice(index, 1);
    setSelectedSolutes(newSolutes);
  };

  const handleSoluteChange = (index: number, field: 'id' | 'concentration', value: number) => {
    const newSolutes = [...selectedSolutes];
    newSolutes[index][field] = value;
    setSelectedSolutes(newSolutes);
  };

  const handleRunSimulation = async () => {
    // Get the first solute's concentration (or default to 0)
    const soluteConcentration = selectedSolutes.length > 0 ? selectedSolutes[0].concentration : 0;
    
    const cannabinoidPercentage = soluteConcentration;
    
    const rawParameters = {
      plant_material: {
        strain: 'Example Strain',
        mass: plantMass,
        particle_size: particleSize,
        bed_porosity: bedPorosity,
        effective_diffusivity: diffusivity,
        cannabinoid_percentage: cannabinoidPercentage,
      },
      solvent_id: selectedSolvent || 0,
      solvent_volume: solventVolume,
      temperature: temperature,
      pressure: pressure,
      duration: duration,
      time_step: timeStep,
      solutes: selectedSolutes.map(solute => ({
        id: solute.id,
        concentration: solute.concentration
      }))
    };

    console.log('Raw simulation parameters:', rawParameters);

    try {
      await onSimulationRun(rawParameters as SimulationParameters);
    } catch (error: any) {
      console.error('Error running simulation:', error);
      if (error.response && error.response.data && error.response.data.error) {
        alert(`Simulation error: ${error.response.data.error}`);
      } else {
        alert(`Error running simulation: ${error.message || 'Unknown error'}`);
      }
    }
  };

  return (
    <Box sx={{ width: '100%', mb: 4 }}>
      <FormControl fullWidth sx={{ mb: 2 }}>
        <InputLabel>Solvent</InputLabel>
        <Select
          value={selectedSolvent || ''}
          label="Solvent"
          onChange={(e) => setSelectedSolvent(Number(e.target.value))}
        >
          {solvents.map((solvent) => (
            <MenuItem key={solvent.id} value={solvent.id}>
              {solvent.name}
            </MenuItem>
          ))}
        </Select>
      </FormControl>
      
      <Grid container spacing={2}>
        <Grid item xs={12} md={1.5}>
          <TextField
            fullWidth
            label="Plant Mass (g)"
            type="number"
            value={plantMass}
            onChange={(e) => setPlantMass(Number(e.target.value))}
            InputProps={{ inputProps: { min: 1 } }}
          />
        </Grid>
        
        <Grid item xs={12} md={1.5}>
          <TextField
            fullWidth
            label="Solvent Volume (L)"
            type="number"
            value={solventVolume}
            onChange={(e) => setSolventVolume(Number(e.target.value))}
            InputProps={{ inputProps: { min: 0.1, step: 0.1 } }}
          />
        </Grid>
        
        <Grid item xs={12} md={1.5}>
          <TextField
            fullWidth
            label="Temperature (°C)"
            type="number"
            value={temperature}
            onChange={(e) => setTemperature(Number(e.target.value))}
          />
        </Grid>
        
        <Grid item xs={12} md={1.5}>
          <TextField
            fullWidth
            label="Pressure (bar)"
            type="number"
            value={pressure}
            onChange={(e) => setPressure(Number(e.target.value))}
          />
        </Grid>
        
        <Grid item xs={12} md={1.5}>
          <TextField
            fullWidth
            label="Duration (min)"
            type="number"
            value={duration}
            onChange={(e) => setDuration(Number(e.target.value))}
            InputProps={{ inputProps: { min: 1 } }}
          />
        </Grid>
        
        <Grid item xs={12} md={1.5}>
          <TextField
            fullWidth
            label="Time Step (min)"
            type="number"
            value={timeStep}
            onChange={(e) => setTimeStep(Number(e.target.value))}
            InputProps={{ inputProps: { min: 0.1, step: 0.1 } }}
          />
        </Grid>
        
        <Grid item xs={12} md={1.5}>
          <TextField
            fullWidth
            label="Particle Size (mm)"
            type="number"
            value={particleSize}
            onChange={(e) => setParticleSize(Number(e.target.value))}
            InputProps={{ inputProps: { min: 0.1, step: 0.1 } }}
          />
        </Grid>
        
        <Grid item xs={12} md={1.5}>
          <TextField
            fullWidth
            label="Bed Porosity"
            type="number"
            value={bedPorosity}
            onChange={(e) => setBedPorosity(Number(e.target.value))}
            InputProps={{ inputProps: { min: 0, max: 1, step: 0.01 } }}
          />
        </Grid>
        
        <Grid item xs={12} md={1.5}>
          <TextField
            fullWidth
            label="Effective Diffusivity (m²/s)"
            type="number"
            value={diffusivity}
            onChange={(e) => setDiffusivity(Number(e.target.value))}
            InputProps={{ 
              inputProps: { min: 1e-12, max: 1e-6, step: 1e-10 },
              inputComponent: ({ inputRef, ...other }) => (
                <input
                  {...other}
                  ref={inputRef}
                  value={diffusivity.toExponential(9)}
                  onChange={(e) => setDiffusivity(Number(e.target.value))}
                />
              )
            }}
          />
        </Grid>
      </Grid>
      
      <Box sx={{ mt: 2, mb: 2 }}>
        <Button 
          variant="outlined" 
          onClick={() => setShowSolutes(!showSolutes)}
          startIcon={showSolutes ? null : <AddIcon />}
        >
          {showSolutes ? "Hide Solutes" : "Add Solutes"}
        </Button>
      </Box>
      
      {showSolutes && (
        <Paper sx={{ p: 2, mb: 2 }}>
          <Typography variant="h6" gutterBottom>
            Solutes
          </Typography>
          
          {selectedSolutes.map((solute, index) => (
            <Box key={index} sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
              <FormControl sx={{ flex: 2, mr: 1 }}>
                <InputLabel>Solute</InputLabel>
                <Select
                  value={solute.id || ''}
                  label="Solute"
                  onChange={(e) => handleSoluteChange(index, 'id', Number(e.target.value))}
                >
                  {solutes.map((s) => (
                    <MenuItem key={s.id} value={s.id}>
                      {s.name}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
              
              <TextField
                sx={{ flex: 1, mr: 1 }}
                label="Concentration %"
                type="number"
                value={solute.concentration}
                onChange={(e) => handleSoluteChange(index, 'concentration', Number(e.target.value))}
                InputProps={{ inputProps: { min: 0, max: 100, step: 0.1 } }}
              />
              
              <IconButton 
                color="error" 
                onClick={() => handleRemoveSolute(index)}
                disabled={selectedSolutes.length === 1}
              >
                <DeleteIcon />
              </IconButton>
            </Box>
          ))}
          
          <Button 
            startIcon={<AddIcon />} 
            onClick={handleAddSolute}
            variant="outlined"
            size="small"
          >
            Add Solute
          </Button>
        </Paper>
      )}
      
      <Button 
        variant="contained" 
        color="primary" 
        onClick={handleRunSimulation}
        disabled={!selectedSolvent || isLoading}
        sx={{ mt: 2 }}
      >
        {isLoading ? 'RUNNING...' : 'RUN SIMULATION'}
      </Button>
    </Box>
  );
};

export default ExtractionForm; 