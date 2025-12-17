import axios, { AxiosError } from 'axios';
import { Compound, SimulationParameters, SimulationResponse } from '../types/simulation';

// Get base URL from browser - this works because we're using port forwarding in docker-compose
const API_BASE_URL = window.location.origin;

// Function to get CSRF token from cookies
const getCSRFToken = () => {
  const name = 'csrftoken=';
  const decodedCookie = decodeURIComponent(document.cookie);
  const cookieArray = decodedCookie.split(';');
  
  for (let i = 0; i < cookieArray.length; i++) {
    let cookie = cookieArray[i].trim();
    if (cookie.indexOf(name) === 0) {
      return cookie.substring(name.length, cookie.length);
    }
  }
  return '';
};

// Create a base axios instance with the correct base URL
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  },
  withCredentials: true  // Important for cookies/CSRF
});

// Add request interceptor to add CSRF token for non-GET requests
api.interceptors.request.use(config => {
  if (config.method !== 'get') {
    const csrfToken = getCSRFToken();
    if (csrfToken) {
      config.headers['X-CSRFToken'] = csrfToken;
    }
  }
  return config;
});

// Simple API client with consistent error handling
export const apiClient = {
  getCompounds: async () => {
    try {
      console.log('Making API request to:', `${API_BASE_URL}/api/digital-twin/compounds/`);
      // First, get the CSRF token by making a GET request
      await axios.get(`${API_BASE_URL}/api/digital-twin/compounds/`);
      const response = await axios.get(`${API_BASE_URL}/api/digital-twin/compounds/`);
      console.log('Raw API response:', response);
      return response.data;
    } catch (error: unknown) {
      console.error('Error fetching compounds:', error);
      throw error;
    }
  },

  runExtraction: async (parameters: SimulationParameters) => {
    try {
      console.log('Sending parameters to API:', parameters);
      // Use our configured API instance with CSRF token handling
      const response = await api.post(`/api/digital-twin/run-extraction/`, parameters);
      console.log('Received response:', response.data);
      return response.data;
    } catch (error: unknown) {
      console.error('Error running extraction:', error);
      if (axios.isAxiosError(error)) {
        const axiosError = error as AxiosError;
        if (axiosError.response) {
          console.error('Error response data:', axiosError.response.data);
          console.error('Error response status:', axiosError.response.status);
          console.error('Error response headers:', axiosError.response.headers);
        }
      }
      throw error;
    }
  },

  getSimulationResults: async (runId: string | number) => {
    try {
      const response = await api.get(`/api/digital-twin/simulation-results/${runId}/`);
      return response.data;
    } catch (error: unknown) {
      console.error('Error fetching simulation results:', error);
      throw error;
    }
  }
};

export default api; 