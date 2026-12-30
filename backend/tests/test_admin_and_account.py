from conftest import PASSWORD, invite_user, new_client


def _id(admin, username):
    return next(u["id"] for u in admin.get("/api/admin/users").json()["users"] if u["username"] == username)


def test_list_users(admin, app):
    invite_user(admin, app, "bruno")
    users = admin.get("/api/admin/users").json()["users"]
    assert [u["username"] for u in users] == ["anna", "bruno"]
    assert users[0]["is_admin"] and not users[1]["is_admin"]


def test_promote_and_disable(admin, app):
    bruno = invite_user(admin, app, "bruno")
    bid = _id(admin, "bruno")
    r = admin.patch(f"/api/admin/users/{bid}", json={"is_admin": True})
    assert r.json()["user"]["is_admin"] is True
    assert bruno.get("/api/admin/users").status_code == 200

    admin.patch(f"/api/admin/users/{bid}", json={"disabled": True})
    assert bruno.get("/api/me").status_code == 401
    r = new_client(app).post("/api/auth/login", json={"username": "bruno", "password": PASSWORD})
    assert r.status_code == 403
    assert "disattivato" in r.json()["detail"]


def test_admin_cannot_lock_themselves_out(admin):
    me = admin.get("/api/me").json()["user"]["id"]
    assert admin.patch(f"/api/admin/users/{me}", json={"is_admin": False}).status_code == 400
    assert admin.patch(f"/api/admin/users/{me}", json={"disabled": True}).status_code == 400
    assert admin.delete(f"/api/admin/users/{me}").status_code == 400


def test_delete_user(admin, app):
    bruno = invite_user(admin, app, "bruno")
    assert admin.delete(f"/api/admin/users/{_id(admin, 'bruno')}").status_code == 200
    assert bruno.get("/api/me").status_code == 401
    assert [u["username"] for u in admin.get("/api/admin/users").json()["users"]] == ["anna"]


def test_admin_status(admin):
    s = admin.get("/api/admin/status").json()
    assert s["users"] == 1 and s["database_bytes"] > 0


def test_update_profile_and_prefs(admin):
    r = admin.patch("/api/me", json={"display_name": "  Anna   Rossi ", "prefs": {"theme": "dark"}})
    user = r.json()["user"]
    assert user["display_name"] == "Anna Rossi"
    assert {k: user["prefs"][k] for k in ("theme", "text_size", "dedupe", "edition")} == {"theme": "dark", "text_size": 1.0, "dedupe": True, "edition": False}
    r = admin.patch("/api/me", json={"prefs": {"text_size": 1.12}})
    assert r.json()["user"]["prefs"]["theme"] == "dark"
    assert r.json()["user"]["prefs"]["text_size"] == 1.12


def test_theme_styles(admin):
    """Varianti del tema: scuro blu notte, grigio o nero; chiaro neutro o carta."""
    prefs = admin.get("/api/me").json()["user"]["prefs"]
    assert (prefs["dark_style"], prefs["light_style"]) == ("notte", "neutro")
    r = admin.patch("/api/me", json={"prefs": {"dark_style": "grigio", "light_style": "carta"}})
    assert (r.json()["user"]["prefs"]["dark_style"], r.json()["user"]["prefs"]["light_style"]) == ("grigio", "carta")
    assert admin.patch("/api/me", json={"prefs": {"dark_style": "nero"}}).json()["user"]["prefs"]["dark_style"] == "nero"
    assert admin.patch("/api/me", json={"prefs": {"dark_style": "viola"}}).status_code == 422


def test_invalid_prefs(admin):
    r = admin.patch("/api/me", json={"prefs": {"theme": "viola"}})
    assert r.status_code == 422
    assert "detail" in r.json()


def test_accent_pref(admin, app):
    """Colore principale salvato nell'account: lo ritrova ogni dispositivo (issue #14)."""
    assert admin.get("/api/me").json()["user"]["prefs"]["accent"] == "galassia"
    r = admin.patch("/api/me", json={"prefs": {"accent": "viola"}})
    assert r.json()["user"]["prefs"]["accent"] == "viola"
    phone = new_client(app)
    phone.post("/api/auth/login", json={"username": "anna", "password": PASSWORD})
    assert phone.get("/api/auth/state").json()["user"]["prefs"]["accent"] == "viola"
    assert admin.patch("/api/me", json={"prefs": {"accent": "system"}}).status_code == 200
    assert admin.patch("/api/me", json={"prefs": {"accent": "#ff0000"}}).status_code == 422


def test_font_prefs(admin):
    """Font dell'interfaccia e del testo degli articoli, salvati nell'account (issue #15)."""
    prefs = admin.get("/api/me").json()["user"]["prefs"]
    assert (prefs["font"], prefs["font_read"]) == ("galactic", "serif")
    r = admin.patch("/api/me", json={"prefs": {"font": "sistema", "font_read": "sans"}})
    prefs = r.json()["user"]["prefs"]
    assert (prefs["font"], prefs["font_read"]) == ("sistema", "sans")
    # I preset aggiunti dopo (#97).
    for font in ("lora", "google", "roboto", "noto"):
        assert admin.patch("/api/me", json={"prefs": {"font": font}}).json()["user"]["prefs"]["font"] == font
    assert admin.patch("/api/me", json={"prefs": {"font": "Comic Sans"}}).status_code == 422
    assert admin.patch("/api/me", json={"prefs": {"font_read": "mono"}}).status_code == 422


def test_change_password_logs_out_other_devices(admin, app):
    phone = new_client(app)
    phone.post("/api/auth/login", json={"username": "anna", "password": PASSWORD})
    r = admin.post("/api/me/password", json={"current": "sbagliata!", "new": "nuova-password-1"})
    assert r.status_code == 403
    r = admin.post("/api/me/password", json={"current": PASSWORD, "new": "nuova-password-1"})
    assert r.status_code == 200
    assert admin.get("/api/me").status_code == 200
    assert phone.get("/api/me").status_code == 401


def test_sessions_list_and_end(admin, app):
    phone = new_client(app)
    phone.post("/api/auth/login", json={"username": "anna", "password": PASSWORD}, headers={"User-Agent": "iPhone"})
    sessions = admin.get("/api/me/sessions").json()["sessions"]
    assert len(sessions) == 2
    other = next(s for s in sessions if not s["current"])
    assert other["user_agent"] == "iPhone"
    assert admin.delete(f"/api/me/sessions/{other['id']}").status_code == 200
    assert phone.get("/api/me").status_code == 401


def test_users_cannot_end_others_sessions(admin, app):
    bruno = invite_user(admin, app, "bruno")
    anna_session = admin.get("/api/me/sessions").json()["sessions"][0]["id"]
    assert bruno.delete(f"/api/me/sessions/{anna_session}").status_code == 404


def test_prefs_saved_together_do_not_overwrite_each_other(admin, app):
    """Due PATCH quasi insieme: la seconda parte dai valori salvati, non da quelli letti prima."""
    from app.deps import current_user, user_from_row

    db = app.state.ctx.db
    with db.session() as conn:
        stale = user_from_row(conn.execute("SELECT * FROM users WHERE username = 'anna'").fetchone())
    assert admin.patch("/api/me", json={"prefs": {"theme": "dark"}}).status_code == 200
    # La seconda richiesta ha letto l'utente prima che la prima salvasse.
    app.dependency_overrides[current_user] = lambda: stale
    try:
        r = admin.patch("/api/me", json={"prefs": {"text_size": 1.12}})
    finally:
        app.dependency_overrides.pop(current_user)
    assert r.json()["user"]["prefs"]["theme"] == "dark"
    assert admin.get("/api/me").json()["user"]["prefs"]["theme"] == "dark"


def test_reader_layout_pref(admin):
    """Sul computer l'articolo sta nella colonna accanto all'elenco o a tutta pagina (#9)."""
    assert admin.get("/api/me").json()["user"]["prefs"]["reader_layout"] == "colonne"
    r = admin.patch("/api/me", json={"prefs": {"reader_layout": "pagina"}})
    assert r.json()["user"]["prefs"]["reader_layout"] == "pagina"
    assert admin.patch("/api/me", json={"prefs": {"reader_layout": "finestra"}}).status_code == 422
