"""Ordre des cartes de « Mes applications » choisi sur ce poste."""


def test_ordre_retenu_sur_le_poste(client):
    assert client.get("/api/apps").json()["order"] == []
    reponse = client.put("/api/order", json={"ids": ["mapline", "specgen", "mapline"]})
    assert reponse.status_code == 200
    assert reponse.json()["order"] == ["mapline", "specgen"]  # doublon retiré
    assert client.get("/api/apps").json()["order"] == ["mapline", "specgen"]
    # Liste vide : retour à l'ordre du catalogue
    client.put("/api/order", json={"ids": []})
    assert client.get("/api/apps").json()["order"] == []


def test_ordre_trop_long_refuse(client):
    assert client.put("/api/order", json={"ids": ["x"] * 501}).status_code == 422
    assert client.put("/api/order", json={"ids": ["x" * 201]}).status_code == 422
    assert client.put("/api/order", json={"ids": "specgen"}).status_code == 422
