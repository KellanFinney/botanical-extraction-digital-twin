import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { Box, Typography, CircularProgress, Alert } from '@mui/material';
import SimulationResultsView from '../components/digitaltwin/SimulationResultsView';
import { apiClient } from '../services/api';

const ResultsPage: React.FC = () => {
  const { id } = useParams();
  const [data, setData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  useEffect(() => {
    const fetchResults = async () => {
      if (!id) return;
      
      try {
        setIsLoading(true);
        const response = await apiClient.getSimulationResults(id);
        console.log("API Response:", response);
        setData(response);
        setError(null);
      } catch (err: any) {
        console.error('Error fetching results:', err);
        setError(err.response?.data?.error || err.message || 'An error occurred');
      } finally {
        setIsLoading(false);
      }
    };
    
    fetchResults();
  }, [id]);

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="80vh">
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Box p={3}>
        <Alert severity="error">
          <Typography variant="h6">Error loading results</Typography>
          <Typography>{error}</Typography>
        </Alert>
      </Box>
    );
  }

  return (
    <Box p={3}>
      <SimulationResultsView results={data} />
    </Box>
  );
};

export default ResultsPage; 