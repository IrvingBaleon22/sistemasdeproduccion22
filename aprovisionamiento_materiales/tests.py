from django.test import TestCase

# Create your tests here.


from decimal import Decimal
from django.test import SimpleTestCase
from .views import _decimal_cantidad


class DecimalCantidadPiezasTests(SimpleTestCase):
    """Regresión: 1.827 Pza NO debe convertirse en 1827 (Existencia total insuficiente)."""

    def test_numeros_json_no_se_reinterpretan(self):
        self.assertEqual(_decimal_cantidad(1.827, 'Pza'), Decimal('1.827'))
        self.assertEqual(_decimal_cantidad(1.7, 'Pza'), Decimal('1.7'))
        self.assertEqual(_decimal_cantidad(29.0, 'Pza'), Decimal('29'))
        self.assertEqual(_decimal_cantidad(29, 'Pza'), Decimal('29'))

    def test_texto_punto_es_decimal_y_coma_de_miles_en_piezas(self):
        self.assertEqual(_decimal_cantidad('1.827', 'Pza'), Decimal('1.827'))
        self.assertEqual(_decimal_cantidad('29.000', 'Pza'), Decimal('29'))
        self.assertEqual(_decimal_cantidad('1,827', 'Pza'), Decimal('1827'))
        self.assertEqual(_decimal_cantidad('22.625.544', 'Pza'), Decimal('22625544'))
