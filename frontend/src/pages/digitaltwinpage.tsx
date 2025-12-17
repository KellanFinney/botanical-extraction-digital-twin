import React, { useState } from 'react';
import { Box, Typography, Container, Paper, Alert } from '@mui/material';
import ExtractionForm from '../components/digitaltwin/ExtractionForm';
import { apiClient } from '../services/api';
import { useNavigate } from 'react-router-dom';
import { SimulationParameters } from '../types/simulation';

const DigitalTwinPage: React.FC = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const handleRunSimulation = async (parameters: SimulationParameters) => {
    setIsLoading(true);
    setError(null);
    
    console.log('Starting simulation with parameters:', parameters);
    
    try {
      const response = await apiClient.runExtraction(parameters);
      console.log('Simulation successful, response:', response);
      navigate(`/results/${response.simulation_run_id}`);
    } catch (error: any) {
      console.error('Error running simulation:', error);
      if (error.response) {
        console.error('Error response data:', error.response.data);
        console.error('Error response status:', error.response.status);
      }
      setError(error.response?.data?.error || error.message || 'An unknown error occurred');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Container maxWidth="lg">
      <Box sx={{ my: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Digital Twin Simulation
        </Typography>
        
        {error && (
          <Alert severity="error" sx={{ mb: 3 }}>
            {error}
          </Alert>
        )}
        
        <Paper elevation={3} sx={{ p: 3 }}>
          <Typography variant="h5" gutterBottom>
            Extraction Parameters
          </Typography>
          <ExtractionForm onSimulationRun={handleRunSimulation} isLoading={isLoading} />
        </Paper>
      </Box>
    </Container>
  );
};

export default DigitalTwinPage; 