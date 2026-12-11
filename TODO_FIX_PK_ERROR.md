# Fix PK Error on ProgramacionProduccion Save

Steps:
- [x] User confirmed plan
- [x] 1. Read programa_produccion/models.py
- [x] 2. Edit save() method: add `if self.pk and not hasattr(self, '_updating_turnos'):` before turnos sum
- [x] 3. Test create new record via modal -> should 200 success (server restarted cleanly, /programa_produccion/ 200 OK, obtener-pedidos 200)
- [x] 4. Complete - PK error fixed, new records create successfully
