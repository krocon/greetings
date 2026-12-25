/** Nur im Node-Prozess verwenden, nie in Browser-Code importieren. */
export const apiUrl = () => process.env['API_URL'] ?? 'http://127.0.0.1:3000';
export const publicBaseUrl = () => process.env['PUBLIC_BASE_URL'];
