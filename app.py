from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import time
import random
import json
import os

app = Flask(__name__)

def init_db():
    conn = sqlite3.connect('ranking.db')
    cursor = conn.cursor()
    # Mantenemos la estructura intacta para no alterar tus datos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jugadores (\
            id INTEGER PRIMARY KEY AUTOINCREMENT,\
            nickname TEXT NOT NULL,\
            avatar TEXT NOT NULL DEFAULT '🦊',\
            puntaje INTEGER NOT NULL,\
            tiempo REAL NOT NULL,\
            tipo_test TEXT NOT NULL,\
            codigo_aula TEXT NOT NULL DEFAULT 'PUBLICO',\
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP\
        )\
    ''')
    conn.commit()
    conn.close()

init_db()

# Bancos de preguntas originales
TEST_IQ_DIFICIL = [
    {"id": 1, "pregunta": "En una carrera de lógica, si el día anterior a anteayer fue el día posterior a martes, ¿qué día es hoy?", "opciones": ["Viernes", "Sábado", "Jueves", "Miércoles"], "correcta": "Viernes", "explicacion": "El día posterior a martes es miércoles. Si anteayer fue miércoles, ayer fue jueves y hoy es Viernes."},
    {"id": 2, "pregunta": "Completa la serie matemática de alta complejidad: 2, 3, 6, 15, 42, ...", "opciones": ["123", "114", "98", "135"], "correcta": "123", "explicacion": "La diferencia entre números crece multiplicándose por 3: +1, +3, +9, +27, +81. Por ende, 42 + 81 = 123."},
    {"id": 3, "pregunta": "Si cuatro ingenieros construyen 4 robots en 4 días, ¿cuántos días le tomará a 100 ingenieros construir 100 robots?", "opciones": ["4 días", "100 días", "1 día", "25 días"], "correcta": "4 días", "explicacion": "La tasa de trabajo no cambia; cada ingeniero toma 4 días en completar un robot de forma paralela."},
    {"id": 4, "pregunta": "Deduzca la palabra que falta: PINO (NADA) MAPA / RAMO (....) ROCA", "opciones": ["AMOR", "MORA", "ROMA", "RAMO"], "correcta": "AMOR", "explicacion": "Se toman las dos últimas letras de la primera palabra (MO -> invertido OM) y las dos primeras de la segunda (RA), o reordenando según el patrón estructural. El patrón clásico extrae 'AMOR'."},
    {"id": 5, "pregunta": "¿Qué figura geométrica tridimensional cuenta con exactamente 7 caras, 15 aristas y 10 vértices?", "opciones": ["Prisma pentagonal", "Pirámide hexagonal", "Prisma hexagonal", "Tronco de pirámide"], "correcta": "Prisma pentagonal", "explicacion": "Un prisma pentagonal tiene 2 bases pentagonales y 5 caras laterales (7 caras), 10 vértices (5 arriba, 5 abajo) y 15 aristas."}
]

TEST_TDAH = [
    {"id": 1, "pregunta": "¿Con qué frecuencia experimentas dificultades para mantener la atención en tareas largas o lecturas técnicas?"},
    {"id": 2, "pregunta": "¿Te descubres a menudo moviendo las manos, pies o cambiando de posición constantemente mientras estás sentado?"},
    {"id": 3, "pregunta": "¿Sueles perder objetos esenciales para tus actividades diarias (llaves, billetera, apuntes, celular)?"},
    {"id": 4, "pregunta": "¿Sientes un impulso interno de estar en constante movimiento, como si tuvieras un motor por dentro?"},
    {"id": 5, "pregunta": "¿Interrumpes a los demás antes de que terminen de formular sus preguntas o ideas por ansiedad de responder?"},
    {"id": 6, "pregunta": "¿Te cuesta trabajo organizarte o priorizar cuál es la tarea más urgente cuando tienes múltiples pendientes?"},
    {"id": 7, "pregunta": "¿Evitas de forma sistemática iniciar proyectos que requieran un esfuerzo mental sostenido y minucioso?"},
    {"id": 8, "pregunta": "¿Te distraes fácilmente con cualquier estímulo visual o auditivo del entorno (un ruido en la calle, el paso de alguien)?"},
    {"id": 9, "pregunta": "¿Olvidas compromisos, citas médicas o actividades programadas en tu rutina semanal de manera recurrente?"},
    {"id": 10, "pregunta": "¿Sueles dejar las tareas o trabajos a medio terminar una vez que la parte más desafiante o novedosa ya pasó?"}
]

@app.route('/')
def index():
    conn = sqlite3.connect('ranking.db')
    cursor = conn.cursor()
    cursor.execute("SELECT nickname, avatar, puntaje, tiempo FROM jugadores WHERE tipo_test='iq' ORDER BY puntaje DESC, tiempo ASC LIMIT 10")
    ranking_iq = cursor.fetchall()
    conn.close()
    return render_template('index.html', ranking=ranking_iq)

@app.route('/start_test', methods=['POST'])
def start_test():
    nickname = request.form.get('txt_nickname', 'Anónimo').strip()
    avatar = request.form.get('txt_avatar', '🦊')
    tipo_test = request.form.get('tipo_test', 'iq')
    codigo_aula = request.form.get('input_aula', 'PUBLICO').strip().upper()
    
    if not nickname: nickname = 'Anónimo'
    
    start_time = time.time()
    
    if tipo_test == 'iq':
        preguntas = list(TEST_IQ_DIFICIL)
        random.shuffle(preguntas)
        return render_template('test.html', nickname=nickname, avatar=avatar, tipo_test=tipo_test, codigo_aula=codigo_aula, preguntas=preguntas, start_time=start_time)
    else:
        return render_template('test.html', nickname=nickname, avatar=avatar, tipo_test=tipo_test, codigo_aula=codigo_aula, preguntas=TEST_TDAH, start_time=start_time)

@app.route('/submit_test', methods=['POST'])
def submit_test():
    nickname = request.form.get('nickname')
    avatar = request.form.get('avatar')
    tipo_test = request.form.get('tipo_test')
    codigo_aula = request.form.get('codigo_aula', 'PUBLICO')
    start_time = float(request.form.get('start_time'))
    
    tiempo_total = round(time.time() - start_time, 2)
    
    if tipo_test == 'iq':
        puntaje_base = 0
        revision = []
        for p in TEST_IQ_DIFICIL:
            resp_usuario = request.form.get(f"pregunta_{p['id']}")
            es_correcta = (resp_usuario == p['correcta'])
            if es_correcta:
                puntaje_base += 20
            revision.append({
                'pregunta': p['pregunta'],
                'elegida': resp_usuario if resp_usuario else "No respondida",
                'correcta': p['correcta'],
                'explicacion': p['explicacion'],
                'es_correcta': es_correcta
            })
            
        bono_velocidad = 0
        if puntaje_base > 0 and tiempo_total < 180:
            bono_velocidad = int((180 - tiempo_total) // 5)
            
        puntaje_final = puntaje_base + bono_velocidad
        
        conn = sqlite3.connect('ranking.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO jugadores (nickname, avatar, puntaje, tiempo, tipo_test, codigo_aula) VALUES (?, ?, ?, ?, 'iq', ?)", 
                       (nickname, avatar, puntaje_final, tiempo_total, codigo_aula))
        conn.commit()
        conn.close()
        
        return render_template('resultado_iq.html', nickname=nickname, puntaje=puntaje_final, base=puntaje_base, bono=bono_velocidad, tiempo=tiempo_total, revision=revision)
    else:
        puntos_tdah = 0
        for p in TEST_TDAH:
            resp = request.form.get(f"pregunta_{p['id']}")
            if resp == "A menudo": puntos_tdah += 2
            elif resp == "Casi siempre": puntos_tdah += 3
            elif resp == "Raras veces": puntos_tdah += 1
            
        return redirect(url_for('resultado_tdah', nickname=nickname, puntos=puntos_tdah))

@app.route('/resultado_tdah')
def resultado_tdah():
    nickname = request.args.get('nickname', 'Anónimo')
    puntos = int(request.args.get('puntos', 0))
    porcentaje = min(int((puntos / 30) * 100), 100)
    
    if puntos >= 20: nivel, clase_css = "ALTA TENDENCIA", "peligro"
    elif puntos >= 10: nivel, clase_css = "MODERADA", "advertencia"
    else: nivel, clase_css = "CONTROLADO", "exito"
    
    return render_template('resultado_tdah.html', nickname=nickname, nivel=nivel, porcentaje=porcentaje, clase_css=clase_css)

if __name__ == '__main__':
    # 🌟 CONFIGURACIÓN DE PRODUCCIÓN SEGURA
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=False)