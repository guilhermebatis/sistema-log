from app.models import Client


def test_client_routes(authenticated_client):
    response = authenticated_client.get('client/')
    assert response.status_code == 200


def test_client_routes_create_client(authenticated_client, app):
    data = {
        'name': 'test1',
        'CPF_CNPJ': '123456789',
        'email': 'test@gmail.com',
        'phone': '123456789',
    }

    response = authenticated_client.post('client/create', data=data)
    assert response.status_code == 302

    with app.app_context():
        client_exist = Client.query.filter_by(name='test1').first()
        assert client_exist is not None


def test_client_routes_update_client(authenticated_client, app):
    with app.app_context():
        data = {
            'name': 'test1',
            'CPF_CNPJ': '123456789',
            'email': 'test@gmail.com',
            'phone': '123456789',
        }

        response = authenticated_client.post('client/create', data=data)
        assert response.status_code == 302

        client_exist = Client.query.filter_by(name='test1').first()
        assert client_exist is not None

        data2 = {
            'name': 'test2',
            'CPF_CNPJ': '987654321',
            'email': 'test2@gmail.com',
            'phone': '987654321',
        }

        response = authenticated_client.post(
            f'client/{client_exist.id}/update',
            data=data2
        )
        assert response.status_code == 302

        client_updated = Client.query.get(client_exist.id)
        assert client_updated.name == 'test2'


def test_client_routes_delete_client(authenticated_client, app):
    with app.app_context():
        data = {
            'name': 'test1',
            'CPF_CNPJ': '123456789',
            'email': 'test@gmail.com',
            'phone': '123456789',
        }

        response = authenticated_client.post('client/create', data=data)
        assert response.status_code == 302

        client_exist = Client.query.filter_by(name='test1').first()
        assert client_exist is not None

        response = authenticated_client.post(
            f'client/{client_exist.id}/delete'
        )
        assert response.status_code == 302

        client_exist = Client.query.filter_by(name='test1').first()
        assert client_exist is None