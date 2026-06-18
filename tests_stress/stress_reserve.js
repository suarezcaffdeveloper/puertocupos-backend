import http from 'k6/http';
import { check, sleep } from 'k6';

// Configuración de la prueba de estrés
export const options = {
    vus: 200,          // 200 camioneros concurrentes (Virtual Users)
    duration: '10s',   // El ataque masivo dura 10 segundos continuos
};

export default function () {
    const url = 'http://localhost:8000/api/v1/slots/reserve';
    
    // Cada camionero virtual simula tener un CUIT/ID único usando el ID de su hilo interno de K6
    const payload = JSON.stringify({
        terminal_capacity_id: 4, // Le pegamos todos a la capacidad ID 1
        user_id: `camionero_bot_${__VU}_${__ITER}`
    });

    const params = {
        headers: {
            'Content-Type': 'application/json',
        },
    };

    // Disparamos la petición POST
    const res = http.post(url, payload, params);

    // Validamos las respuestas esperadas por negocio:
    // O nos devuelve 201 (Cupo asignado) o nos devuelve 409 (Ya no quedan cupos)
    // Cualquier otra respuesta (como un 500) significa que el servidor colapsó.
    check(res, {
        'Respuesta es exitosa (201) o rechazo controlado (409)': (r) => r.status === 201 || r.status === 409,
        'No hubo errores de servidor (500)': (r) => r.status !== 500,
    });

    // Pequeño delay aleatorio entre ejecuciones del mismo bot para simular comportamiento humano
    sleep(0.1);
}