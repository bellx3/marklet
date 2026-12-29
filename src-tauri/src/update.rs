//! 업데이트 확인 로직 (U 트랙). GitHub Releases latest를 하루 1회 조회해
//! 현재 버전보다 새 버전이 있는지 판정한다.
//!
//! ★ 실패(오프라인·서버 오류·깨진 응답)는 조용히 무시한다 — 알림이 안 뜨는 것뿐,
//!   앱 동작에 영향이 없어야 한다. 조회는 동기 WinHTTP라 시작 시 별도 스레드에서
//!   부른다(U-02/U-03 배선). 순수 판정은 네트워크 없이 시험한다.

use std::cmp::Ordering;
use std::time::{SystemTime, UNIX_EPOCH};

/// 최신 릴리즈를 묻는 주소.
pub const LATEST_URL: &str = "https://api.github.com/repos/bellx3/marklet/releases/latest";
/// 클릭하면 여는 릴리즈 페이지.
pub const RELEASES_URL: &str = "https://github.com/bellx3/marklet/releases/latest";
/// 다시 확인할 때까지의 간격(초). 하루 1회.
pub const UPDATE_INTERVAL_SECS: i64 = 86400;
/// 조회 타임아웃(밀리초).
const TIMEOUT_MS: u32 = 10_000;
/// 응답 본문 상한(바이트). 릴리즈 JSON은 수 KB다.
const MAX_BODY: usize = 1 << 20;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct UpdateInfo {
    /// 새 버전 태그(앞의 `v`는 뺀 것, 예: `1.2.0`).
    pub latest: String,
    /// 브라우저로 열 릴리즈 페이지.
    pub url: &'static str,
}

/// 지금 시각(UNIX 초). 못 구하면 0.
pub fn now_unix() -> i64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs() as i64)
        .unwrap_or(0)
}

/// 마지막 확인 시각으로부터 간격이 지났으면 다시 확인한다. 한 번도 확인한 적이 없으면 확인한다.
pub fn should_check(last: Option<i64>, now: i64) -> bool {
    match last {
        None => true,
        Some(l) => now.saturating_sub(l) >= UPDATE_INTERVAL_SECS,
    }
}

/// 릴리즈 JSON 본문에서 `tag_name`을 뽑는다. 없거나 깨졌으면 None.
pub fn parse_latest_tag(body: &str) -> Option<String> {
    let v: serde_json::Value = serde_json::from_str(body).ok()?;
    let tag = v.get("tag_name")?.as_str()?;
    let tag = tag.trim();
    if tag.is_empty() {
        None
    } else {
        Some(tag.to_string())
    }
}

/// `1.2.3` · `v1.2.3` 같은 태그를 숫자 수열로 나눈다. `-` 뒤(프리릴리즈 접미사)는 버린다.
/// 숫자가 아닌 칸이 하나라도 있으면 None.
fn parse_version(tag: &str) -> Option<Vec<u32>> {
    let core = tag.trim().strip_prefix('v').unwrap_or(tag.trim());
    let core = core.split('-').next().unwrap_or(core);
    if core.is_empty() {
        return None;
    }
    let parts: Vec<u32> = core.split('.').map(|p| p.parse::<u32>().ok()).collect::<Option<_>>()?;
    if parts.is_empty() {
        None
    } else {
        Some(parts)
    }
}

/// 두 버전 중 어느 쪽이 더 큰지. 둘 중 하나라도 해석 못 하면 None.
/// `1.2` 와 `1.2.0` 은 같다(없는 칸은 0으로 채운다).
pub fn compare_versions(current: &str, latest: &str) -> Option<Ordering> {
    let a = parse_version(current)?;
    let b = parse_version(latest)?;
    let n = a.len().max(b.len());
    for i in 0..n {
        let x = a.get(i).copied().unwrap_or(0);
        let y = b.get(i).copied().unwrap_or(0);
        match x.cmp(&y) {
            Ordering::Equal => continue,
            other => return Some(other),
        }
    }
    Some(Ordering::Equal)
}

/// 최신 태그가 현재보다 새 버전이면 알림 정보, 그 외(없음·동일·오래됨·깨짐)는 None.
pub fn evaluate_update(current: &str, latest_tag: Option<&str>) -> Option<UpdateInfo> {
    let tag = latest_tag?;
    if compare_versions(current, tag) != Some(Ordering::Less) {
        return None;
    }
    Some(UpdateInfo {
        latest: parse_version(tag)
            .map(|parts| parts.iter().map(|p| p.to_string()).collect::<Vec<_>>().join("."))
            .unwrap_or_else(|| tag.trim().strip_prefix('v').unwrap_or(tag).to_string()),
        url: RELEASES_URL,
    })
}

/// 최신 릴리즈 태그를 조회한다. 실패는 전부 None으로 조용히 넘긴다.
pub fn fetch_latest_tag() -> Option<String> {
    #[cfg(windows)]
    {
        fetch_latest_tag_winhttp()
    }
    #[cfg(not(windows))]
    {
        None
    }
}

#[cfg(windows)]
fn fetch_latest_tag_winhttp() -> Option<String> {
    use windows::Win32::Networking::WinHttp::*;

    type Handle = *mut std::ffi::c_void;
    let close = |h: Handle| unsafe { let _ = WinHttpCloseHandle(h); };

    // ★ windows 0.62 바인딩은 핸들을 raw pointer로 주고 호출이 unsafe다.
    let session = unsafe {
        WinHttpOpen(
            windows::core::w!("Marklet"),
            WINHTTP_ACCESS_TYPE_NO_PROXY,
            windows::core::PCWSTR::default(),
            windows::core::PCWSTR::default(),
            0,
        )
    };
    if session.is_null() {
        return None;
    }
    let mut session_opt = Some(session);
    let result = (|| -> Option<String> {
        let session = session_opt.take()?;
        let connect = unsafe { WinHttpConnect(session, windows::core::w!("api.github.com"), 443, 0) };
        if connect.is_null() {
            return None;
        }
        let mut connect_opt = Some(connect);
        let inner = (|| -> Option<String> {
            let connect = connect_opt.take()?;
            let request = unsafe {
                WinHttpOpenRequest(
                    connect,
                    windows::core::w!("GET"),
                    windows::core::w!("/repos/bellx3/marklet/releases/latest"),
                    windows::core::w!("1.1"),
                    windows::core::PCWSTR::default(),
                    std::ptr::null(),
                    WINHTTP_FLAG_SECURE,
                )
            };
            if request.is_null() {
                return None;
            }
            let mut request_opt = Some(request);
            let body = (|| -> Option<Vec<u8>> {
                let request = request_opt.take()?;
                let timeout_bytes = TIMEOUT_MS.to_le_bytes();
                unsafe {
                    let _ = WinHttpSetOption(
                        Some(request as *const _),
                        WINHTTP_OPTION_RECEIVE_TIMEOUT,
                        Some(&timeout_bytes),
                    );
                    let _ = WinHttpSetOption(
                        Some(request as *const _),
                        WINHTTP_OPTION_CONNECT_TIMEOUT,
                        Some(&timeout_bytes),
                    );
                }
                let headers_utf16: Vec<u16> =
                    "Accept: application/vnd.github+json\r\nUser-Agent: Marklet\r\n".encode_utf16().collect();
                unsafe {
                    WinHttpSendRequest(request, Some(&headers_utf16), None, 0, 0, 0).ok()?;
                    WinHttpReceiveResponse(request, std::ptr::null_mut()).ok()?;
                }
                let mut buf = Vec::new();
                loop {
                    let mut chunk = vec![0u8; 8192];
                    let mut read: u32 = 0;
                    let ok = unsafe {
                        WinHttpReadData(
                            request,
                            chunk.as_mut_ptr() as *mut _,
                            chunk.len() as u32,
                            &mut read,
                        )
                    };
                    if ok.is_err() || read == 0 {
                        break;
                    }
                    buf.extend_from_slice(&chunk[..read as usize]);
                    if buf.len() > MAX_BODY {
                        return None;
                    }
                }
                Some(buf)
            })();
            if let Some(r) = request_opt.take() {
                close(r);
            }
            let body = body?;
            parse_latest_tag(&String::from_utf8_lossy(&body))
        })();
        if let Some(c) = connect_opt.take() {
            close(c);
        }
        inner
    })();
    if let Some(s) = session_opt.take() {
        close(s);
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_tag_name_from_release_json() {
        let body = r#"{"tag_name":"v1.2.0","name":"1.2.0"}"#;
        assert_eq!(parse_latest_tag(body), Some("v1.2.0".into()));
        assert_eq!(parse_latest_tag(r#"{"tag_name":""}"#), None);
        assert_eq!(parse_latest_tag(r#"{"name":"x"}"#), None);
        assert_eq!(parse_latest_tag("not json"), None);
    }

    #[test]
    fn compares_versions_numerically() {
        assert_eq!(compare_versions("1.1.2", "1.1.3"), Some(Ordering::Less));
        assert_eq!(compare_versions("1.1.2", "v1.2.0"), Some(Ordering::Less));
        assert_eq!(compare_versions("1.2.0", "1.1.9"), Some(Ordering::Greater));
        assert_eq!(compare_versions("1.2", "1.2.0"), Some(Ordering::Equal));
        assert_eq!(compare_versions("1.1.2", "1.1.2"), Some(Ordering::Equal));
        assert_eq!(compare_versions("1.1.2", "abc"), None);
        assert_eq!(compare_versions("1.1.2", "1.10.0"), Some(Ordering::Less));
    }

    #[test]
    fn evaluate_only_reports_newer() {
        let info = evaluate_update("1.1.2", Some("v1.2.0")).unwrap();
        assert_eq!(info.latest, "1.2.0");
        assert_eq!(info.url, RELEASES_URL);
        assert_eq!(evaluate_update("1.1.2", Some("1.1.2")), None);
        assert_eq!(evaluate_update("1.2.0", Some("1.1.9")), None);
        assert_eq!(evaluate_update("1.1.2", None), None);
    }

    #[test]
    fn should_check_once_a_day() {
        assert!(should_check(None, 1_000_000));
        assert!(should_check(Some(1_000_000), 1_000_000 + 86_400));
        assert!(!should_check(Some(1_000_000), 1_000_000 + 86_399));
        assert!(!should_check(Some(2_000_000), 1_000_000));
    }
}
