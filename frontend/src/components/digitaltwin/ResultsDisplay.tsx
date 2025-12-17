import React from 'react';
import { Box, Typography, Grid, Paper, Divider, Table, TableBody, TableCell, TableContainer, TableHead, TableRow } from '@mui/material';
import { SimulationResponse } from '../../types/simulation';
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
} from 'chart.js';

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

interface ResultsDisplayProps {
  results: SimulationResponse;
}

const ResultsDisplay: React.FC<ResultsDisplayProps> = ({ results }) => {
  console.log("Results received:", results);
  
  if (!results) {
    return <Box><Typography>Loading results...</Typography></Box>;
  }

  if (!results.result) {
    return (
      <Box>
        <Typography variant="h4" gutterBottom>Simulation Results</Typography>
        <Paper elevation={3} sx={{ p: 3 }}>
          <Typography color="error">
            Error: No result data available. Run ID: {results.run_id}
          </Typography>
        </Paper>
      </Box>
    );
  }

  const runId = results?.run_id ?? 'N/A';
  
  // Get the last value from mass_extracted_g array (final extracted mass)
  const massExtractedArray = results?.result?.mass_extracted_g ?? [];
  const totalExtractedMass = massExtractedArray.length > 0 
    ? massExtractedArray[massExtractedArray.length - 1] 
    : 0;
  
  // Get the last value from efficiency_pct array (final efficiency)
  const efficiencyArray = results?.result?.efficiency_pct ?? [];
  const finalEfficiency = efficiencyArray.length > 0 
    ? efficiencyArray[efficiencyArray.length - 1] 
    : 0;

  // Get time points for the chart
  const timePoints = results?.result?.time_points ?? [];
  
  // Prepare chart data
  const chartData = {
    labels: timePoints,
    datasets: [
      {
        label: 'Mass Extracted (mg)',
        data: massExtractedArray.map(val => val * 1000), // Convert g to mg
        borderColor: 'rgb(75, 192, 192)',
        backgroundColor: 'rgba(75, 192, 192, 0.5)',
        tension: 0.1,
      },
      {
        label: 'Concentration (g/L)',
        data: results?.result?.concentration_g_l ?? [],
        borderColor: 'rgb(255, 99, 132)',
        backgroundColor: 'rgba(255, 99, 132, 0.5)',
        tension: 0.1,
      }
    ],
  };

  const chartOptions = {
    responsive: true,
    plugins: {
      legend: {
        position: 'top' as const,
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

  // Check if k_eff and solubility_limit exist
  const kEff = results.result.k_eff !== undefined ? results.result.k_eff : 'N/A';
  const solubilityLimit = results.result.solubility_limit !== undefined ? results.result.solubility_limit : 'N/A';

  return (
    <Box>
      <Typography variant="h4" gutterBottom>Simulation Results</Typography>
      
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} md={4}>
          <Paper elevation={2} sx={{ p: 2 }}>
            <Typography variant="h6">Run ID</Typography>
            <Typography variant="h4">{runId}</Typography>
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={4}>
          <Paper elevation={2} sx={{ p: 2 }}>
            <Typography variant="h6">Total Extracted Mass</Typography>
            <Typography variant="h4">
              {(totalExtractedMass * 1000).toFixed(4)} mg
            </Typography>
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={4}>
          <Paper elevation={2} sx={{ p: 2 }}>
            <Typography variant="h6">Extraction Efficiency</Typography>
            <Typography variant="h4">
              {(finalEfficiency * 100).toFixed(2)}%
            </Typography>
          </Paper>
        </Grid>
      </Grid>

      <Paper elevation={3} sx={{ p: 3, mb: 4 }}>
        <Typography variant="h5" gutterBottom>Extraction Process Chart</Typography>
        <Box sx={{ height: 400 }}>
          <Line options={chartOptions} data={chartData} />
        </Box>
      </Paper>
      
      <Grid container spacing={3}>
        <Grid item xs={12} md={6}>
          <Paper elevation={3} sx={{ p: 3 }}>
            <Typography variant="h5" gutterBottom>Simulation Parameters</Typography>
            <TableContainer>
              <Table>
                <TableBody>
                  <TableRow>
                    <TableCell><strong>Mass Transfer Coefficient (k_eff)</strong></TableCell>
                    <TableCell>{kEff}</TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell><strong>Solubility Limit</strong></TableCell>
                    <TableCell>{typeof solubilityLimit === 'number' ? `${solubilityLimit} g/L` : solubilityLimit}</TableCell>
                  </TableRow>
                  {timePoints.length > 0 && (
                    <>
                      <TableRow>
                        <TableCell><strong>Simulation Duration</strong></TableCell>
                        <TableCell>{timePoints[timePoints.length - 1]} minutes</TableCell>
                      </TableRow>
                      {timePoints.length > 1 && (
                        <TableRow>
                          <TableCell><strong>Time Step</strong></TableCell>
                          <TableCell>{timePoints[1] - timePoints[0]} minutes</TableCell>
                        </TableRow>
                      )}
                    </>
                  )}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={6}>
          <Paper elevation={3} sx={{ p: 3 }}>
            <Typography variant="h5" gutterBottom>Extraction Process Details</Typography>
            <Typography variant="body1" paragraph>
              The simulation used a Peng-Robinson equation of state model to calculate the saturation pressure.
              The extraction process was simulated using a mass transfer model with the following properties:
            </Typography>
            <Typography variant="body2">
              <strong>Solvent:</strong> n-Butane
            </Typography>
            <Typography variant="body2">
              <strong>Temperature:</strong> 298.15 K (25°C)
            </Typography>
            <Typography variant="body2">
              <strong>Pressure:</strong> 20.0 bar
            </Typography>
            <Typography variant="body2">
              <strong>Solute:</strong> THC
            </Typography>
          </Paper>
        </Grid>
      </Grid>

      {timePoints.length > 0 && (
        <Paper elevation={3} sx={{ p: 3, mt: 4 }}>
          <Typography variant="h5" gutterBottom>Raw Data</Typography>
          <TableContainer sx={{ maxHeight: 400 }}>
            <Table stickyHeader size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Time (min)</TableCell>
                  <TableCell>Mass Extracted (mg)</TableCell>
                  <TableCell>Concentration (g/L)</TableCell>
                  <TableCell>Efficiency (%)</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {timePoints.map((time, index) => (
                  <TableRow key={index}>
                    <TableCell>{time}</TableCell>
                    <TableCell>{(massExtractedArray[index] * 1000).toFixed(6)}</TableCell>
                    <TableCell>{results.result.concentration_g_l[index].toFixed(6)}</TableCell>
                    <TableCell>{(results.result.efficiency_pct[index] * 100).toFixed(6)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Paper>
      )}
    </Box>
  );
};

export default ResultsDisplay; 