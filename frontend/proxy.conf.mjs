// `ng serve` hands /api to the backend. In the dev compose stack that is the api service.
export default {
  '/api': { target: process.env.API_URL ?? 'http://localhost:8000' },
};
