import http from 'k6/http';
import { check } from 'k6';

const base = __ENV.BASE_URL || 'http://127.0.0.1:8080';

export const options = {
  stages: [
    { duration: '20s', target: 10 },
    { duration: '30s', target: 50 },
    { duration: '30s', target: 100 },
    { duration: '30s', target: 200 },
    { duration: '10s', target: 0 },
  ],
  thresholds: {
    http_req_duration: ['p(95)<300'],
    http_req_failed: ['rate<0.01'],
  },
};

export default function () {
  const response = http.get(`${base}/proxy/api/items`);
  check(response, {
    'HTTP 200': (r) => r.status === 200,
    'three products returned': (r) => {
      try {
        return Array.isArray(r.json()) && r.json().length === 3;
      } catch {
        return false;
      }
    },
  });
}
