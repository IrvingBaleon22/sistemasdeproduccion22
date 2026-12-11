from django.contrib.auth import get_user_model # pyright: ignore[reportMissingModuleSource]
from django.test import TestCase # pyright: ignore[reportMissingModuleSource]
from django.urls import reverse # pyright: ignore[reportMissingModuleSource]

from .models import Molde


class MoldesCrudTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser('admin', 'a@a.com', 'x')
        self.client.force_login(self.user)
        self.molde = Molde.objects.create(
            clave='TEST-1', familia='PRUEBA', descripcion='Molde de prueba',
            entradas=5, salidas=2, existencia=3, ubicacion='ALM', status='ACTIVO',
        )

    def test_actualizar_rapido(self):
        r = self.client.post(reverse('moldes:actualizar', args=[self.molde.pk]), {
            'entradas': 10, 'salidas': 4, 'existencia': 6,
            'ubicacion': 'PLASTICOS T', 'status': 'INACTIVO', 'observaciones': 'nota',
            'next_qs': '?familia=PRUEBA',
        })
        self.assertRedirects(r, reverse('moldes:index') + '?familia=PRUEBA', fetch_redirect_response=False)
        self.molde.refresh_from_db()
        self.assertEqual((self.molde.entradas, self.molde.salidas, self.molde.existencia), (10, 4, 6))
        self.assertEqual(self.molde.ubicacion, 'PLASTICOS T')
        self.assertEqual(self.molde.status, 'INACTIVO')

    def test_actualizar_rechaza_negativos(self):
        self.client.post(reverse('moldes:actualizar', args=[self.molde.pk]), {
            'entradas': -1, 'salidas': 0, 'existencia': 0,
        })
        self.molde.refresh_from_db()
        self.assertEqual(self.molde.entradas, 5)

    def test_next_qs_no_permite_redireccion_externa(self):
        r = self.client.post(reverse('moldes:actualizar', args=[self.molde.pk]), {
            'entradas': 5, 'salidas': 2, 'existencia': 3, 'next_qs': 'http://evil.com',
        })
        self.assertEqual(r['Location'], reverse('moldes:index'))

    def test_eliminar_solo_por_post(self):
        url = reverse('moldes:eliminar', args=[self.molde.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertTrue(Molde.objects.filter(pk=self.molde.pk).exists())
        self.client.post(url)
        self.assertFalse(Molde.objects.filter(pk=self.molde.pk).exists())

    def test_editar_clave_duplicada_es_rechazada(self):
        Molde.objects.create(clave='TEST-2')
        r = self.client.post(reverse('moldes:editar', args=[self.molde.pk]), {
            'clave': 'TEST-2', 'entradas': 0, 'salidas': 0, 'existencia': 0,
        })
        self.assertEqual(r.status_code, 200)
        self.molde.refresh_from_db()
        self.assertEqual(self.molde.clave, 'TEST-1')

    def test_lista_muestra_botones(self):
        r = self.client.get(reverse('moldes:index'))
        self.assertContains(r, 'btn-actualizar-molde')
        self.assertContains(r, 'btn-eliminar-molde')
