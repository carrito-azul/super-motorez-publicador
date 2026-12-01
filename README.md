# Super Motorez - publicador automatico

- `calendario.csv`: que se publica y cuando (un Reel al dia a las 18:00, hora Colombia). Para pausar un video, cambia
  `aprobado` a `No`.
- `mediciones.csv` y `rendimiento.md`: metricas de cada Reel (1 h, 3 h, 24 h, 72 h, 7 dias) e informe para CODE ART.
- `registro.log`: lo que hizo el sistema en cada ciclo.
- Los videos se guardan temporalmente en el release `videos` y se borran al publicarse.
- Los tokens estan en Settings > Secrets (cifrados, no visibles).
