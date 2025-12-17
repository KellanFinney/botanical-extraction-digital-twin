import React from 'react';
import { Box, Typography, Grid, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Button, Collapse } from '@mui/material';
import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  ChartData,
  ChartOptions,
} from 'chart.js';
import MassFlowSankey from './MassFlowSankey';

// Register Chart.js components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

// Define interfaces for our data structures
interface TimeSeriesPoint {
  time: number;
  mass_extracted: number;
  concentration?: number;
  efficiency?: number;
}

interface SimulationParameters {
  temperature: number;
  pressure: number;
  particle_size: number;
  bed_porosity: number;
  effective_diffusivity: number;
  solvent_volume: number;
  duration: number;
}

interface SimulationResultData {
  time_series: TimeSeriesPoint[];
  cannabinoid_mass: number;
  cannabinoid_efficiency: number;
  cannabinoid_yield?: number;
  terpene_mass: number;
  terpene_percentage: number;
  terpene_yield?: number;
  raffinate_mass: number;
  raffinate_percentage: number;
  total_input_mass: number;
}

interface SimulationResultsProps {
  results: {
    parameters: SimulationParameters;
    results: SimulationResultData;
    visualizations: any;
  };
}

const SimulationResultsView: React.FC<SimulationResultsProps> = ({ results }) => {
  console.log("Results received in SimulationResultsView:", results);
  
  if (!results) {
    return <Box><Typography>Loading results...</Typography></Box>;
  }

  // Extract data from the structure
  const parameters = results.parameters || {} as SimulationParameters;
  const simulationResults = results.results || {} as SimulationResultData;
  const visualizations = results.visualizations || {};

  // Extract values for display
  const temperature = parameters.temperature || 'N/A';
  const pressure = parameters.pressure || 'N/A';
  const particleSize = parameters.particle_size || 'N/A';
  const bedPorosity = parameters.bed_porosity || 'N/A';
  const effectiveDiffusivity = parameters.effective_diffusivity || 'N/A';
  const solventVolume = parameters.solvent_volume || 'N/A';
  const duration = parameters.duration || 'N/A';

  // Extract yields
  const cannabinoidYield = simulationResults.cannabinoid_mass || 
                          simulationResults.cannabinoid_yield || 0;
  const cannabinoidPercentage = simulationResults.cannabinoid_efficiency || 0;
  const terpeneYield = simulationResults.terpene_mass || 
                      simulationResults.terpene_yield || 0;
  const terpenePercentage = simulationResults.terpene_percentage || 0;
  const raffinateYield = simulationResults.raffinate_mass || 0;
  const raffinatePercentage = simulationResults.raffinate_percentage || 0;
  const totalInputMass = simulationResults.total_input_mass || 0;

  // Get time series data if available
  const timeSeries = simulationResults.time_series || [];
  
  // Prepare chart data if time series is available
  let chartData: ChartData<'line'> = {
    labels: [],
    datasets: [],
  };

  if (timeSeries.length > 0) {
    // Use the time series data for the chart
    chartData = {
      labels: timeSeries.map((point: TimeSeriesPoint) => point.time),
      datasets: [
        {
          label: 'Mass Extracted (g)',
          data: timeSeries.map((point: TimeSeriesPoint) => point.mass_extracted),
          borderColor: 'rgb(75, 192, 192)',
          backgroundColor: 'rgba(75, 192, 192, 0.5)',
          tension: 0.1,
        }
      ],
    };
  }

  const chartOptions: ChartOptions<'line'> = {
    responsive: true,
    plugins: {
      legend: {
        position: 'top',
      },
      title: {
        display: true,
        text: 'Extraction Process Over Time',
      },
    },
    scales: {
      y: {
        beginAtZero: true,
      },
    },
  };

  const [showDebug, setShowDebug] = React.useState(false);

  // Calculate total and verify percentages
  const totalMass = cannabinoidYield + terpeneYield + raffinateYield;
  // Verify total matches expected input mass
  if (Math.abs(totalMass - totalInputMass) > 0.01) {
    console.warn('Mass balance discrepancy detected');
  }

  return (
    <Box>
      <Typography variant="h4" gutterBottom>Simulation Results</Typography>
      
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} md={4}>
          <Paper elevation={2} sx={{ p: 2 }}>
            <Typography variant="h6">Cannabinoid Mass Recovery Yield</Typography>
            <Typography variant="h4">
              {cannabinoidYield.toFixed(2)} g ({cannabinoidPercentage.toFixed(2)}%)
            </Typography>
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={4}>
          <Paper elevation={2} sx={{ p: 2 }}>
            <Typography variant="h6">Terpene Yield</Typography>
            <Typography variant="h4">
              {terpeneYield.toFixed(2)} g ({terpenePercentage.toFixed(2)}%)
            </Typography>
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={4}>
          <Paper elevation={2} sx={{ p: 2 }}>
            <Typography variant="h6">Raffinate Yield</Typography>
            <Typography variant="h4">
              {raffinateYield.toFixed(2)} g ({raffinatePercentage.toFixed(2)}%)
            </Typography>
          </Paper>
        </Grid>
      </Grid>

      {timeSeries.length > 0 && (
        <Paper elevation={3} sx={{ p: 3, mb: 4 }}>
          <Typography variant="h5" gutterBottom>Extraction Process Chart</Typography>
          <Box sx={{ height: 400 }}>
            <Line options={chartOptions} data={chartData} />
          </Box>
        </Paper>
      )}
      
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Paper elevation={3} sx={{ p: 3 }}>
            <Typography variant="h5" gutterBottom>Simulation Parameters</Typography>
            <TableContainer>
              <Table>
                <TableBody>
                  <TableRow>
                    <TableCell><strong>Temperature</strong></TableCell>
                    <TableCell>{temperature} °C</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Pressure</strong></TableCell>
                    <TableCell>{pressure} bar</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Particle Size</strong></TableCell>
                    <TableCell>{particleSize} mm</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Bed Porosity</strong></TableCell>
                    <TableCell>{bedPorosity}</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Effective Diffusivity</strong></TableCell>
                    <TableCell>{effectiveDiffusivity} m²/s</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Solvent Volume</strong></TableCell>
                    <TableCell>{solventVolume} L</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Duration</strong></TableCell>
                    <TableCell>{duration} minutes</TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={6}>
          <Paper elevation={3} sx={{ p: 3 }}>
            <Typography variant="h5" gutterBottom>Mass Balance</Typography>
            <TableContainer>
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell>Component</TableCell>
                    <TableCell>Mass (g)</TableCell>
                    <TableCell>Percentage (%)</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  <TableRow>
                    <TableCell>Cannabinoids</TableCell>
                    <TableCell>{cannabinoidYield.toFixed(2)}</TableCell>
                    <TableCell>{cannabinoidPercentage.toFixed(2)}</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell>Terpenes</TableCell>
                    <TableCell>{terpeneYield.toFixed(2)}</TableCell>
                    <TableCell>{terpenePercentage.toFixed(2)}</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell>Raffinate</TableCell>
                    <TableCell>{raffinateYield.toFixed(2)}</TableCell>
                    <TableCell>{raffinatePercentage.toFixed(2)}</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Total</strong></TableCell>
                    <TableCell>{totalMass.toFixed(2)}</TableCell>
                    <TableCell>100.00</TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
        </Grid>
      </Grid>

      {visualizations.mass_flow && (
        <Paper elevation={3} sx={{ p: 3, mt: 4 }}>
          <Typography variant="h5" gutterBottom>Mass Flow Diagram</Typography>
          <MassFlowSankey 
            nodes={visualizations.mass_flow.nodes} 
            links={visualizations.mass_flow.links} 
          />
        </Paper>
      )}

      <Paper elevation={3} sx={{ p: 3, mt: 4 }}>
        <Box display="flex" justifyContent="space-between" alignItems="center">
          <Typography variant="h5" gutterBottom>Debug Information</Typography>
          <Button 
            variant="outlined" 
            size="small" 
            onClick={() => setShowDebug(!showDebug)}
          >
            {showDebug ? 'Hide' : 'Show'} Debug Data
          </Button>
        </Box>
        <Collapse in={showDebug}>
          <Typography variant="body2" component="pre" sx={{ whiteSpace: 'pre-wrap', mt: 2 }}>
            {JSON.stringify(results, null, 2)}
          </Typography>
        </Collapse>
      </Paper>
    </Box>
  );
};

export default SimulationResultsView; 