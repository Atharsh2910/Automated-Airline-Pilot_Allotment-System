import axios from 'axios';

const API_BASE = 'http://localhost:8000/api/v1';

export const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json'
  }
});

// Allocations & NL Query API
export const getDashboardStats = () => api.get('/dashboard/stats').then(res => res.data);

export const submitNLQuery = (query: string) => 
  api.post('/nl-query/', { query, max_results: 20 }).then(res => res.data);

// find-pilots merges NL intent by searching for available pilots for a specific flight
export const findPilotsForFlight = (flightId: number, justify = true) => 
  api.post(`/allocations/find-pilots?flight_id=${flightId}&justify=${justify}`).then(res => res.data);

// Suggest -> creates Pending allocation
export const suggestPilot = (pilotId: number, flightId: number, justification: string) =>
  api.post('/allocations/suggest', {
    pilot_id: pilotId,
    flight_id: flightId,
    managed_by: 1, // mock admin ID
    justification
  }).then(res => res.data);

// Approve / Decline
export const approveSuggestion = (allocationId: number) =>
  api.post(`/allocations/approve/${allocationId}`, { approved_by: 1, approval_notes: "Approved via Chat UI" }).then(res => res.data);

export const declineSuggestion = (allocationId: number, reason: string) =>
  api.post(`/allocations/decline/${allocationId}`, { declined_by: 1, reason }).then(res => res.data);
