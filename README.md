<div align="center">

# ⚽ Football Result Predictor

**Un copiloto para porras de fútbol: probabilidades frías, el marcador que más puntos da y avisos cuando salen las alineaciones.**

LaLiga · Champions League · Copa del Rey

![estado](https://img.shields.io/badge/estado-en%20construcci%C3%B3n-15803d)
![python](https://img.shields.io/badge/python-3.12-15803d)
![coste](https://img.shields.io/badge/coste-0%20%E2%82%AC-15803d)

**[Abrir la web →](https://adri4you101.github.io/football-result-predictor/)**

</div>

---

## ¿Qué hace?

Para cada partido de la jornada:

| | |
|---|---|
| 📊 **1X2 en %** | Probabilidad de victoria local, empate y victoria visitante. |
| 🎯 **Los 3 marcadores más probables** | Cada uno con su probabilidad. |
| 🏆 **El mejor marcador para la porra** | El que **más puntos esperados** da con las reglas de la porra, que no siempre es el más probable. |
| 📋 **Alineación oficial vs once habitual** | Cuando sale el once (~1 h antes), detecta qué titulares faltan y recalcula. |
| 📲 **Aviso a Telegram** | Si la alineación cambia el marcador recomendado. |
| 📒 **Registro honesto** | Modelo vs pronóstico propio vs resultado real, jornada a jornada. |

## ¿Por qué el marcador "más probable" no siempre es el mejor?

Con estas reglas de puntuación:

| | Tendencia | Diferencia de goles | Exacto |
|---|:-:|:-:|:-:|
| **Victoria** | 2 | 3 | 6 |
| **Empate** | 3 | – | 6 |

un empate acertado da como mínimo 3 puntos y una victoria con solo el signo, 2. Por eso la herramienta calcula, para cada marcador posible, **cuántos puntos daría de media** y recomienda el máximo.

## Cómo funciona

```
 Fuentes gratuitas            GitHub Actions                   GitHub Pages
 ─────────────────            ──────────────                   ────────────
 resultados, calendario  ──▶  modelo Dixon-Coles          ──▶  web móvil
 cuotas previas               + cuotas                         (lista de jornada
 alineaciones                 + once habitual                   y detalle de partido)
                              ▼
                              aviso a Telegram
```

- **Modelo:** goles por equipo tipo Poisson / Dixon-Coles, con más peso a los partidos recientes, combinado con las probabilidades implícitas de las cuotas.
- **Resultado que se evalúa:** a los 90 min en LaLiga; en Champions y Copa, tras prórroga y penaltis con los goles de la tanda sumados (2-2 y 4-3 en penaltis = 6-5), simulando ambas.
- **Sin servidores ni coste:** todo se ejecuta en GitHub Actions y se publica como web estática.

## Sobre la precisión

Nada de cifras mágicas: la precisión **se mide** con partidos reales y validación temporal (cada semana el modelo solo ve partidos anteriores), y se publica tal cual en [`docs/EVALUACION.md`](docs/EVALUACION.md).

Primera medición, fuera de muestra: LaLiga 2026/27 hasta diciembre (141 partidos; el peso modelo/cuotas se eligió con la 2025/26):

| | Acierto 1X2 | Exactos | Puntos/partido |
|---|:-:|:-:|:-:|
| Modelo + cuotas (50/50) | 56,0% | 13,5% | 1,79 |
| Solo cuotas | 57,4% | 14,2% | 1,86 |
| Ingenuo (2-1 al favorito) | 55,3% | 12,1% | 1,74 |

Con tan pocos partidos, ±0,1 puntos por partido es ruido.

## Estado

🚧 En construcción. El avance está en [`docs/PROGRESO.md`](docs/PROGRESO.md) y las decisiones en [`docs/DECISIONES.md`](docs/DECISIONES.md).

- [x] Fase 1: LaLiga
- [x] Fase 2: Champions y Copa del Rey (con prórroga y penaltis como puntúa Kicktipp)
- [ ] Fase 3: alineaciones + avisos a Telegram
- [ ] Fase 4: eliminatorias a punto
- [ ] Fase 5: registro de pronósticos y comparación
- [ ] Fase 6: porra del bar
- [ ] Fase 7: calidad
- [ ] Fase X: previa del partido

Detalle en [`docs/FASES.md`](docs/FASES.md).

## Stack

Python · pandas · SciPy · GitHub Actions · GitHub Pages · Telegram Bot API

---

<div align="center"><sub>Proyecto personal. No es un consejo de apuestas.</sub></div>
