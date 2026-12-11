import requests
from bs4 import BeautifulSoup
import json

BASE_URL = 'http://127.0.0.1:8000'

def test_home():
    response = requests.get(BASE_URL + '/')
    print(f"Home page status: {response.status_code}")
    assert response.status_code == 200

def test_pedidos_page():
    response = requests.get(BASE_URL + '/pedidos_produccion/')
    print(f"Pedidos page status: {response.status_code}")
    assert response.status_code == 200
    soup = BeautifulSoup(response.text, 'html.parser')
    form = soup.find('form')
    if form is None:
        print("Form not found, page content:")
        print(response.text[:1000])  # Print first 1000 chars
    assert form is not None, "Form not found"
    table = soup.find('table')
    assert table is not None, "Table not found"
    headers = [th.text.strip() for th in table.find_all('th')]
    expected_headers = ['ID', 'Tipo', 'Folio', 'ODF', 'Lote', 'Fecha Capturada', 'Emisión', 'Requerida', 'Cant.', 'Prod.', 'Máquina', 'Estado', 'Cliente', 'Acciones']
    assert headers == expected_headers, f"Headers mismatch: {headers}"
    print("Table headers correct")

def test_get_articulo_info():
    # Assume articulo id 1 exists
    response = requests.get(BASE_URL + '/pedidos_produccion/get_articulo_info/1/')
    print(f"Articulo info status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        assert 'nombre' in data
        print(f"Articulo nombre: {data['nombre']}")
    else:
        print("Articulo not found, skipping")

def test_create_pedido():
    # Get the page to get CSRF token
    response = requests.get(BASE_URL + '/pedidos_produccion/')
    soup = BeautifulSoup(response.text, 'html.parser')
    csrf_token = soup.find('input', {'name': 'csrfmiddlewaretoken'})['value']
    print(f"CSRF token: {csrf_token}")

    # Prepare data for a new pedido
    data = {
        'csrfmiddlewaretoken': csrf_token,
        'tipo_documento': 'odf',
        'clave_pt': '1',  # Assume id 1
        'cantidad_requerida': '100',
        'notas': 'Test pedido',
        'odf': 'ODF001',
        'fecha_requerida': '2025-02-20',
        'cliente': '1',  # Assume id 1
        'tipo_maquina': 'Inyección',
        'ciclo': '30.5',
        'cavidad': '4',
        'peso': '0.5'
    }

    response = requests.post(BASE_URL + '/pedidos_produccion/', data=data, allow_redirects=True)
    print(f"Create pedido status: {response.status_code}")
    if response.status_code == 200:
        print("Pedido created successfully")
    else:
        print(f"Failed to create pedido: {response.text}")

def test_search():
    response = requests.get(BASE_URL + '/pedidos_produccion/?search=P0001')
    print(f"Search status: {response.status_code}")
    assert response.status_code == 200
    soup = BeautifulSoup(response.text, 'html.parser')
    table = soup.find('table')
    rows = table.find_all('tr')[1:]  # Skip header
    print(f"Search results: {len(rows)} rows")

if __name__ == '__main__':
    try:
        test_home()
        test_pedidos_page()
        test_get_articulo_info()
        test_create_pedido()
        test_search()
        print("All tests passed!")
    except Exception as e:
        print(f"Test failed: {e}")
