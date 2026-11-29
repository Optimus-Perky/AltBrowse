//! A signed-in user's own account page (28 Nov 2026: "there doesn't seem to be a way to check
//! your account details or reset your password"):
//!
//!   GET  /account                       who you are (name, photo, local or domain, admin), your
//!                                       signed-in devices, change password (local accounts)
//!   POST /account/sign-in               user name + password (domain first, as for browsers)
//!   GET  /account/open?code=..          from AltBrowse's "Manage account": a one-time code
//!   POST /account/password              current, new twice; other devices stay signed in unless asked
//!   POST /account/sign-out-device       one device
//!   POST /account/sign-out-everywhere   every device and page, this one too
//!   GET  /account/sign-out              this page only
//!   GET  /account/photo                 the profile photo
//!   POST /api/account/link              (a browser's own token) -> {"path": "/account/open?code=.."}
//!
//! The page's sign-in is the extension store's web session (storeweb.rs: the same cookie, a device
//! token kept HttpOnly, SameSite=Lax so no other site can post a form with it). No JavaScript. The
//! code in /account/open is not a password: it works once, for a minute, and only says which user
//! asked from a browser that was already signed in.

use axum::Router;
use axum::extract::{Form, RawQuery, State};
use axum::http::{HeaderMap, StatusCode, header};
use axum::response::{IntoResponse, Redirect, Response};
use axum::routing::{get, post};
use serde::Deserialize;

use crate::admin::{esc, page, when};
use crate::storeweb::{clear_web_cookie, web_cookie, web_token, web_user};
use crate::web::{App, with_db};
use crate::{store, storeweb};

pub fn routes() -> Router<App> {
    Router::new()
        .route("/account", get(account_page))
        .route("/account/", get(account_page))
        .route("/account/sign-in", post(sign_in))
        .route("/account/open", get(open))
        .route("/account/password", post(password))
        .route("/account/sign-out-device", post(sign_out_device))
        .route("/account/sign-out-everywhere", post(sign_out_everywhere))
        .route("/account/sign-out", get(sign_out))
        .route("/account/photo", get(photo))
        .route("/api/account/link", post(link))
}

/// What the sign-in pages say about a forgotten password.
pub(crate) fn forgotten_note(domain: bool) -> String {
    format!(
        "<p class=d>{}Forgotten your password? An admin can set a new one for you (on this server's admin page).</p>",
        if domain { "With a domain account, use your Windows user name and password. " } else { "" }
    )
}

fn sign_in_page(app: &App, note: &str) -> Response {
    page(
        "Your account",
        &format!(
            "<h1>Your account</h1><div class=card>{}<p>Sign in to see your account, the devices signed in to it, and to change your password.</p>\
<form method=post action=/account/sign-in><label>User name<input type=text name=user autocomplete=username></label>\
<label>Password<input type=password name=password autocomplete=current-password></label><button>Sign in</button></form>{}</div>\
<p class=d>In AltBrowse: the profile menu, <b>Manage account</b>, opens this page signed in.</p>",
            if note.is_empty() { String::new() } else { format!("<p class=err>{}</p>", esc(note)) },
            forgotten_note(app.ldap.is_some())
        ),
    )
}

fn signed_in(token: &str, h: &HeaderMap) -> Response {
    ([(header::SET_COOKIE, web_cookie(token, h))], Redirect::to("/account")).into_response()
}

async fn account_page(State(app): State<App>, h: HeaderMap) -> Response {
    view(&app, &h, "", true).await
}

/// The page for the signed-in user, with `note` (`ok`: shown as done, else as a problem).
async fn view(app: &App, h: &HeaderMap, note: &str, ok: bool) -> Response {
    let Some(u) = web_user(app, h).await else { return sign_in_page(app, if ok { "" } else { note }) };
    let current = web_token(h);
    let uid = u.id;
    let who = u.clone();
    let Ok(Ok((acc, devices, display, photo))) = with_db(app, move |db| -> rusqlite::Result<_> {
        Ok((store::account(db, uid)?, store::user_devices(db, uid, current.as_deref())?, store::display_name(db, &who), store::photo_sha(db, uid)))
    })
    .await
    else {
        return (StatusCode::INTERNAL_SERVER_ERROR, "database error").into_response();
    };
    let Some(acc) = acc else { return sign_in_page(app, "") };
    let domain = acc.source == "domain";
    let mut body = String::from("<h1>Your account</h1>");
    if !note.is_empty() {
        body += &format!("<p class={}>{}</p>", if ok { "ok" } else { "err" }, esc(note));
    }
    body += "<div class=card>";
    if photo.is_some() {
        body += "<img src=/account/photo alt=\"\" width=88 height=88 style=\"float:right;border-radius:50%;object-fit:cover\">";
    }
    body += &format!(
        "<h2 style=margin-top:0>{}</h2><table><tr><th>User name</th><td>{}</td></tr><tr><th>Account</th><td>{}</td></tr>\
<tr><th>Admin</th><td>{}</td></tr><tr><th>Since</th><td>{}</td></tr></table></div>",
        esc(&display),
        esc(&acc.user.name),
        if domain { "Domain account: you sign in with your Windows user name and password" } else { "Local account: its password is kept on this server" },
        if acc.user.is_admin { "Yes (<a href=/admin>admin page</a>)" } else { "No" },
        esc(&when(Some(&acc.created)))
    );
    body += "<div class=card><h3 style=margin-top:0>Signed in</h3><table><tr><th>Device</th><th>Signed in</th><th>Last seen</th><th></th></tr>";
    for d in &devices {
        body += &format!(
            "<tr><td>{}{}</td><td>{}</td><td>{}</td><td><form class=inline method=post action=/account/sign-out-device>\
<input type=hidden name=id value={}><button class=plain>Sign out</button></form></td></tr>",
            esc(&d.name),
            if d.current { " <span class=d>(this page)</span>" } else { "" },
            esc(&when(Some(&d.created))),
            esc(&when(d.last_seen.as_deref())),
            d.id
        );
    }
    body += "</table><form method=post action=/account/sign-out-everywhere><button>Sign out everywhere</button></form>\
<p class=d>Signs out every browser and page signed in to this account, this one too. Sign in again with your password.</p></div>";
    body += "<div class=card><h3 style=margin-top:0>Password</h3>";
    if domain {
        body += &format!("<p>{}</p>", esc(store::DOMAIN_PASSWORD_NOTE));
    } else {
        body += "<form method=post action=/account/password><label>Current password<input type=password name=current autocomplete=current-password></label>\
<label>New password (at least 8 characters)<input type=password name=new autocomplete=new-password></label>\
<label>New password again<input type=password name=again autocomplete=new-password></label>\
<label style=font-weight:400><input type=checkbox name=others value=1> Sign out my other devices</label>\
<button>Change password</button></form><p class=d>Your other devices stay signed in unless you tick the box.</p>";
    }
    body += "</div><p><a href=/account/sign-out>Sign out of this page</a></p>";
    page("Your account", &body)
}

#[derive(Deserialize)]
struct Creds {
    user: String,
    password: String,
}

async fn sign_in(State(app): State<App>, h: HeaderMap, Form(f): Form<Creds>) -> Response {
    match crate::web::authenticate(&app, f.user, f.password, "Account page".into()).await {
        Ok(Ok((_, token))) => signed_in(&token, &h),
        Ok(Err(e)) => sign_in_page(&app, &e),
        Err(r) => r,
    }
}

async fn open(State(app): State<App>, h: HeaderMap, RawQuery(raw): RawQuery) -> Response {
    let code = storeweb::query_pairs(raw.as_deref().unwrap_or("")).into_iter().find(|(k, _)| k == "code").map(|(_, v)| v).unwrap_or_default();
    let r = with_db(&app, move |db| -> Result<Option<String>, String> {
        match store::use_link(db, &code).map_err(|e| e.to_string())? {
            Some(uid) => store::issue_token(db, uid, "Account page").map(Some),
            None => Ok(None),
        }
    })
    .await;
    match r {
        Ok(Ok(Some(token))) => signed_in(&token, &h),
        Ok(_) => sign_in_page(&app, "That link has run out (it works once, for a minute). Sign in here, or use Manage account in AltBrowse again."),
        Err(r) => r,
    }
}

#[derive(Deserialize)]
struct NewPassword {
    current: String,
    new: String,
    again: String,
    #[serde(default)]
    others: Option<String>,
}

async fn password(State(app): State<App>, h: HeaderMap, Form(f): Form<NewPassword>) -> Response {
    let Some(u) = web_user(&app, &h).await else { return Redirect::to("/account").into_response() };
    if f.new != f.again {
        return view(&app, &h, "The two new passwords are different: nothing changed.", false).await;
    }
    let keep = web_token(&h);
    let others = f.others.is_some();
    match with_db(&app, move |db| store::change_password(db, u.id, &f.current, &f.new, others, keep.as_deref())).await {
        Ok(Ok(n)) if others => view(&app, &h, &format!("Password changed. Signed out {n} other devices: sign them in with the new password."), true).await,
        Ok(Ok(_)) => view(&app, &h, "Password changed. Your other devices stay signed in.", true).await,
        Ok(Err(e)) => view(&app, &h, &e, false).await,
        Err(r) => r,
    }
}

#[derive(Deserialize)]
struct OneDevice {
    id: i64,
}

async fn sign_out_device(State(app): State<App>, h: HeaderMap, Form(f): Form<OneDevice>) -> Response {
    let Some(u) = web_user(&app, &h).await else { return Redirect::to("/account").into_response() };
    let cur = web_token(&h);
    let r = with_db(&app, move |db| -> rusqlite::Result<(Option<store::Device>, usize)> {
        let d = store::user_devices(db, u.id, cur.as_deref())?.into_iter().find(|d| d.id == f.id);
        Ok((d, store::sign_out_device(db, u.id, f.id)?))
    })
    .await;
    match r {
        Ok(Ok((Some(d), 1))) if d.current => ([(header::SET_COOKIE, clear_web_cookie())], Redirect::to("/account")).into_response(),
        Ok(Ok((Some(d), 1))) => view(&app, &h, &format!("Signed out {}.", d.name), true).await,
        Ok(Ok(_)) => view(&app, &h, "That device was already signed out.", false).await,
        Ok(Err(_)) => (StatusCode::INTERNAL_SERVER_ERROR, "database error").into_response(),
        Err(r) => r,
    }
}

async fn sign_out_everywhere(State(app): State<App>, h: HeaderMap) -> Response {
    let Some(u) = web_user(&app, &h).await else { return Redirect::to("/account").into_response() };
    let name = u.name.clone();
    let n = match with_db(&app, move |db| store::sign_out_all(db, &name, None)).await {
        Ok(Ok(n)) => n,
        Ok(Err(_)) => return (StatusCode::INTERNAL_SERVER_ERROR, "database error").into_response(),
        Err(r) => return r,
    };
    let html = page(
        "Signed out everywhere",
        &format!(
            "<h1>Signed out everywhere</h1><div class=card><p class=ok>Signed out {n} browsers and pages, this one too.</p>\
<p>To use AltBrowse sync again, sign in on each PC: the profile menu, <b>Sign in</b>.</p><p><a href=/account>Sign in here</a></p></div>"
        ),
    );
    ([(header::SET_COOKIE, clear_web_cookie())], html).into_response()
}

async fn sign_out(State(app): State<App>, h: HeaderMap) -> Response {
    if let Some(t) = web_token(&h) {
        let _ = with_db(&app, move |db| store::sign_out(db, &t)).await;
    }
    ([(header::SET_COOKIE, clear_web_cookie())], Redirect::to("/account")).into_response()
}

async fn photo(State(app): State<App>, h: HeaderMap) -> Response {
    let Some(u) = web_user(&app, &h).await else { return StatusCode::UNAUTHORIZED.into_response() };
    match with_db(&app, move |db| store::photo(db, u.id)).await {
        Ok(Ok(Some((ctype, data, _)))) => ([(header::CONTENT_TYPE, ctype), (header::CACHE_CONTROL, "private, no-store".to_string())], data).into_response(),
        Ok(_) => StatusCode::NOT_FOUND.into_response(),
        Err(r) => r,
    }
}

/// From a signed-in browser (its own token): where to open its user's account page, signed in.
async fn link(State(app): State<App>, h: HeaderMap) -> Response {
    let u = match crate::web::signed_in(&app, &h).await {
        Ok(u) => u,
        Err(r) => return r,
    };
    match with_db(&app, move |db| store::issue_link(db, u.id)).await {
        Ok(Ok(code)) => axum::Json(serde_json::json!({ "path": format!("/account/open?code={code}") })).into_response(),
        Ok(Err(_)) => (StatusCode::INTERNAL_SERVER_ERROR, "database error").into_response(),
        Err(r) => r,
    }
}

#[cfg(test)]
#[allow(clippy::unwrap_used)]
mod tests {
    use axum::body::Body;
    use axum::http::{Request, StatusCode};
    use http_body_util::BodyExt;
    use tower::ServiceExt;

    use crate::store;

    async fn call(app: &axum::Router, req: Request<Body>) -> (StatusCode, Option<String>, String) {
        let r = app.clone().oneshot(req).await.unwrap();
        let s = r.status();
        let c = r.headers().get("set-cookie").map(|v| v.to_str().unwrap().split(';').next().unwrap().to_string());
        (s, c, String::from_utf8_lossy(&r.into_body().collect().await.unwrap().to_bytes()).to_string())
    }
    fn get(path: &str, cookie: Option<&str>) -> Request<Body> {
        let mut r = Request::get(path);
        if let Some(c) = cookie {
            r = r.header("cookie", c);
        }
        r.body(Body::empty()).unwrap()
    }
    fn form(path: &str, body: &str, cookie: Option<&str>) -> Request<Body> {
        let mut r = Request::post(path).header("content-type", "application/x-www-form-urlencoded");
        if let Some(c) = cookie {
            r = r.header("cookie", c);
        }
        r.body(Body::from(body.to_string())).unwrap()
    }
    fn api_sign_in(user: &str, pw: &str, device: &str) -> Request<Body> {
        Request::post("/api/sign-in")
            .header("content-type", "application/json")
            .body(Body::from(serde_json::json!({"user": user, "password": pw, "device": device}).to_string()))
            .unwrap()
    }
    fn bearer(method: &str, path: &str, token: &str) -> Request<Body> {
        Request::builder().method(method).uri(path).header("authorization", format!("Bearer {token}")).body(Body::empty()).unwrap()
    }
    fn token(body: &str) -> String {
        serde_json::from_str::<serde_json::Value>(body).unwrap()["token"].as_str().unwrap().to_string()
    }

    #[tokio::test]
    async fn local_account_page() {
        let db = store::open(":memory:").unwrap();
        store::add_user(&db, "sam", "old password", false).unwrap();
        let app = crate::web::router(db, None);
        // Not signed in: the sign-in form, and what to do about a forgotten password.
        let (_, _, html) = call(&app, get("/account", None)).await;
        assert!(html.contains("action=/account/sign-in") && html.contains("An admin can set a new one"));
        let (_, _, b) = call(&app, api_sign_in("sam", "old password", "Blue")).await;
        let blue = token(&b);
        let (_, _, b) = call(&app, api_sign_in("sam", "old password", "Purple")).await;
        let purple = token(&b);
        let (s, cookie, _) = call(&app, form("/account/sign-in", "user=sam&password=wrong", None)).await;
        assert!(s == StatusCode::OK && cookie.is_none());
        let (s, cookie, _) = call(&app, form("/account/sign-in", "user=sam&password=old+password", None)).await;
        assert_eq!(s, StatusCode::SEE_OTHER);
        let c = cookie.unwrap();
        let (_, _, html) = call(&app, get("/account", Some(&c))).await;
        assert!(html.contains("<td>sam</td>") && html.contains("Local account") && html.contains("<td>No</td>"));
        assert!(html.contains("Blue") && html.contains("Purple") && html.contains("Account page <span class=d>(this page)</span>"));
        assert!(html.contains("action=/account/password"));

        // Change password: wrong current, the two new ones different, then right.
        let (_, _, html) = call(&app, form("/account/password", "current=nope&new=new+password&again=new+password", Some(&c))).await;
        assert!(html.contains("That isn&#39;t your current password."));
        let (_, _, html) = call(&app, form("/account/password", "current=old+password&new=new+password&again=other+password", Some(&c))).await;
        assert!(html.contains("The two new passwords are different"));
        let (_, _, html) = call(&app, form("/account/password", "current=old+password&new=new+password&again=new+password", Some(&c))).await;
        assert!(html.contains("Password changed. Your other devices stay signed in."));
        assert_eq!(call(&app, api_sign_in("sam", "old password", "X")).await.0, StatusCode::UNAUTHORIZED);
        assert_eq!(call(&app, api_sign_in("sam", "new password", "X")).await.0, StatusCode::OK);
        assert_eq!(call(&app, bearer("GET", "/api/me", &blue)).await.0, StatusCode::OK);

        // One device signed out: the others carry on.
        let id = html.split("Blue").nth(1).unwrap().split("name=id value=").nth(1).unwrap().split('>').next().unwrap().to_string();
        let (_, _, html) = call(&app, form("/account/sign-out-device", &format!("id={id}"), Some(&c))).await;
        assert!(html.contains("Signed out Blue."));
        assert_eq!(call(&app, bearer("GET", "/api/me", &blue)).await.0, StatusCode::UNAUTHORIZED);
        assert_eq!(call(&app, bearer("GET", "/api/me", &purple)).await.0, StatusCode::OK);
        assert_eq!(call(&app, get("/account", Some(&c))).await.0, StatusCode::OK);

        // Sign out everywhere: every device and this page.
        let (_, cleared, html) = call(&app, form("/account/sign-out-everywhere", "", Some(&c))).await;
        assert!(html.contains("Signed out everywhere") && cleared.unwrap().ends_with('='));
        assert_eq!(call(&app, bearer("GET", "/api/me", &purple)).await.0, StatusCode::UNAUTHORIZED);
        let (_, _, html) = call(&app, get("/account", Some(&c))).await;
        assert!(html.contains("action=/account/sign-in"));
    }

    #[tokio::test]
    async fn manage_account_link_for_a_domain_account() {
        let db = store::open(":memory:").unwrap();
        let alice = store::domain_user(&db, "alice", true).unwrap();
        let device = store::issue_token(&db, alice.id, "Purple").unwrap();
        let app = crate::web::router(db, None);
        // Only a signed-in browser gets a link.
        assert_eq!(call(&app, bearer("POST", "/api/account/link", "not-a-token")).await.0, StatusCode::UNAUTHORIZED);
        let (s, _, b) = call(&app, bearer("POST", "/api/account/link", &device)).await;
        assert_eq!(s, StatusCode::OK);
        let path = serde_json::from_str::<serde_json::Value>(&b).unwrap()["path"].as_str().unwrap().to_string();
        assert!(path.starts_with("/account/open?code="));
        let (s, cookie, _) = call(&app, get(&path, None)).await;
        assert_eq!(s, StatusCode::SEE_OTHER);
        let c = cookie.unwrap();
        let (_, _, html) = call(&app, get("/account", Some(&c))).await;
        assert!(html.contains("Domain account") && html.contains("Ctrl+Alt+Del") && html.contains("admin page"));
        assert!(!html.contains("action=/account/password"));
        let (_, _, html) = call(&app, form("/account/password", "current=x&new=a+new+password&again=a+new+password", Some(&c))).await;
        assert!(html.contains("Ctrl+Alt+Del") && !html.contains("Password changed"));
        // The link worked once.
        let (_, cookie, html) = call(&app, get(&path, None)).await;
        assert!(cookie.is_none() && html.contains("That link has run out"));
    }
}
