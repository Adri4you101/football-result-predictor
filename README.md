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
- **Resultado que se evalúa:** a los 90 min en liga y después de penaltis en las eliminatorias, simulando la prórroga y la tanda.
- **Sin servidores ni coste:** todo se ejecuta en GitHub Actions y se publica como web estática.

## Sobre la precisión

Nada de cifras mágicas: la precisión **se mide** con partidos reales y validación temporal (cada semana el modelo solo ve partidos anteriores), y se publica tal cual en [`docs/EVALUACION.md`](docs/EVALUACION.md).

Primera medición, LaLiga desde julio de 2025 (521 partidos):

| | Acierto 1X2 | Exactos | Puntos/partido |
|---|:-:|:-:|:-:|
| Modelo + cuotas | 53,7% | 14,8% | 1,80 |
| Ingenuo (2-1 al favorito) | 54,3% | 11,5% | 1,70 |

## Estado

🚧 En construcción. El avance está en [`docs/PROGRESO.md`](docs/PROGRESO.md) y las decisiones en [`docs/DECISIONES.md`](docs/DECISIONES.md).

- [x] Diseño
- [x] Comprobación de fuentes de datos (co.uk; el resto, pendiente de claves)
- [x] Primera versión: LaLiga
- [ ] Champions y Copa del Rey
- [ ] Alineaciones automáticas + avisos
- [ ] Registro y comparación

## Stack

Python · pandas · SciPy · GitHub Actions · GitHub Pages · Telegram Bot API

---

<div align="center"><sub>Proyecto personal. No es un consejo de apuestas.</sub></div>
