# Investigación prospectiva de Amelio Crypto

Desde la instrumentación del 20 de diciembre de 2026 se registran la señal, la cotización observada y la separación porcentual entre SMA10 y SMA50. No se modifican las cuatro estrategias activas, Buy & Hold, el capital, los costes ni el plazo oficial.

`python report.py` genera `data/report.json` a partir de `data/state.json`. Separa comisiones, deslizamiento, resultado neto y resultado contable antes de costes observados; reconcilia la caja y las posiciones y compara con liquidez y Buy & Hold. Añadir costes al P&L no equivale a simular de nuevo sin costes. La cobertura se infiere de los huecos registrados, no garantiza todos los datos.

`python research.py` compara dos carteras nuevas e independientes, exclusivamente virtuales: Tendencia original y una variante de histéresis que compra con separación SMA superior a 0,25 % y vende con separación inferior a -0,25 %. Se conserva la misma asignación, costes y stop; ambas empiezan con la primera nueva observación y ven las mismas cotizaciones. No se rellenan huecos con cotizaciones inventadas. La hipótesis es reducir rotación y coste, no presupone más beneficios. No sumar estas carteras al capital de la prueba oficial.

La variante queda fijada de antemano. Evaluar tras acumular observaciones suficientes y diversidad de mercados, incluyendo una fase posterior fuera de muestra; no optimizar con los primeros resultados. Antes de promover un cambio, exigir beneficio neto, comparación con liquidez y Buy & Hold, cobertura y riesgo razonables. Ninguna operación real.
