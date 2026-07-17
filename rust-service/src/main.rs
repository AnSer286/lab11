//! rust-service — a tiny stateless HTTP service for the ЛР 11 containerisation
//! lab. Exposes /health and /info and supports a --healthcheck self-probe so
//! the container HEALTHCHECK works without curl in the image.

use std::env;
use std::io::{Read, Write};
use std::net::TcpStream;
use std::process::exit;

use tiny_http::{Header, Method, Response, Server};

/// route maps a (method, path) pair to an (HTTP status, JSON body). Pure — it
/// touches no sockets, so it is unit-testable on its own.
fn route(method: &Method, path: &str) -> (u16, String) {
    match (method, path) {
        (Method::Get, "/health") => (200, r#"{"status":"ok","service":"rust"}"#.to_string()),
        (Method::Get, "/info") => {
            (200, r#"{"service":"rust","language":"Rust"}"#.to_string())
        }
        _ => (404, r#"{"error":"not found"}"#.to_string()),
    }
}

/// healthcheck opens a raw HTTP/1.0 GET /health to the local port and returns
/// an exit code (0 healthy, 1 otherwise). Avoids pulling in an HTTP client.
fn healthcheck(port: &str) -> i32 {
    let stream = TcpStream::connect(format!("127.0.0.1:{port}"));
    let mut stream = match stream {
        Ok(s) => s,
        Err(_) => return 1,
    };
    if stream
        .write_all(b"GET /health HTTP/1.0\r\nHost: localhost\r\n\r\n")
        .is_err()
    {
        return 1;
    }
    let mut buf = String::new();
    if stream.read_to_string(&mut buf).is_err() {
        return 1;
    }
    if buf.starts_with("HTTP/1.0 200") || buf.starts_with("HTTP/1.1 200") {
        0
    } else {
        1
    }
}

fn main() {
    let port = env::var("PORT").unwrap_or_else(|_| "8081".to_string());

    if env::args().any(|a| a == "--healthcheck") {
        exit(healthcheck(&port));
    }

    let addr = format!("0.0.0.0:{port}");
    let server = Server::http(&addr).expect("failed to bind");
    eprintln!("rust-service listening on {addr}");

    let json_header: Header = "Content-Type: application/json".parse().unwrap();
    for request in server.incoming_requests() {
        let (status, body) = route(request.method(), request.url());
        let response = Response::from_string(body)
            .with_status_code(status)
            .with_header(json_header.clone());
        if let Err(err) = request.respond(response) {
            eprintln!("respond error: {err}");
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn health_returns_200_and_service() {
        let (status, body) = route(&Method::Get, "/health");
        assert_eq!(status, 200);
        assert!(body.contains("\"service\":\"rust\""));
        assert!(body.contains("\"status\":\"ok\""));
    }

    #[test]
    fn info_returns_200() {
        let (status, body) = route(&Method::Get, "/info");
        assert_eq!(status, 200);
        assert!(body.contains("Rust"));
    }

    #[test]
    fn unknown_path_returns_404() {
        let (status, _) = route(&Method::Get, "/nope");
        assert_eq!(status, 404);
    }

    #[test]
    fn wrong_method_returns_404() {
        let (status, _) = route(&Method::Post, "/health");
        assert_eq!(status, 404);
    }
}
