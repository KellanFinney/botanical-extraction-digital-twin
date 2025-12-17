import React from 'react';
import { Box, Typography, Button, Paper, Grid } from '@mui/material';
import { Link } from 'react-router-dom';

const HomePage: React.FC = () => {
  return (
    <Box>
      <Paper elevation={3} sx={{ p: 4, mb: 4, textAlign: 'center' }}>
        <Typography variant="h3" component="h1" gutterBottom>
          Digital Twin Simulation Platform
        </Typography>
        <Typography variant="h5" component="h2" gutterBottom color="text.secondary">
          Simulate and optimize extraction processes
        </Typography>
        <Button 
          component={Link} 
          to="/digital-twin" 
          variant="contained" 
          size="large" 
          sx={{ mt: 2 }}
        >
          Start Simulation
        </Button>
      </Paper>

      <Grid container spacing={4}>
        <Grid item xs={12} md={4}>
          <Paper elevation={2} sx={{ p: 3, height: '100%' }}>
            <Typography variant="h5" gutterBottom>
              Accurate Modeling
            </Typography>
            <Typography>
              Our digital twin platform provides accurate modeling of extraction processes
              based on thermodynamic principles and empirical data.
            </Typography>
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper elevation={2} sx={{ p: 3, height: '100%' }}>
            <Typography variant="h5" gutterBottom>
              Process Optimization
            </Typography>
            <Typography>
              Optimize your extraction parameters to maximize yield and efficiency
              while minimizing costs and resource usage.
            </Typography>
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper elevation={2} sx={{ p: 3, height: '100%' }}>
            <Typography variant="h5" gutterBottom>
              Visualization Tools
            </Typography>
            <Typography>
              Visualize your extraction process with interactive charts, diagrams,
              and data visualizations to gain deeper insights.
            </Typography>
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
};

export default HomePage; 