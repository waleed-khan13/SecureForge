use super::*;
use std::collections::BTreeSet;

pub fn group(repo: &Path, scans: &[V]) -> Vec<V> {
    let prefix = format!("{}/", repo.to_string_lossy().replace('\\', "/"));
    let mut groups: BTreeMap<(String, String, u64), (BTreeSet<String>, BTreeSet<String>)> =
        BTreeMap::new();
    for scan in scans {
        for item in scan["items"].as_array().into_iter().flatten() {
            let raw = item["file"]
                .as_str()
                .unwrap_or("")
                .replace('"', "")
                .replace('\\', "/");
            let file = raw
                .strip_prefix(&prefix)
                .unwrap_or(&raw)
                .trim_start_matches('/')
                .to_string();
            let id = item["id"].as_str().unwrap_or("");
            let primary = item["canonical"].as_str().unwrap_or(id);
            let key = (primary.into(), file, item["line"].as_u64().unwrap_or(0));
            let (ids, sources) = groups.entry(key).or_default();
            ids.insert(id.into());
            sources.insert(scan["name"].as_str().unwrap_or("").into());
        }
    }
    groups.into_iter().map(|((id,file,line),(aliases,sources))|json!({"id":id,"file":file,"line":line,"identifiers":aliases,"tools":sources})).collect()
}

pub fn canonicalize(scanner: &str, raw: &V, items: &mut V) {
    if scanner != "osv-scanner" {
        return;
    }
    let mut aliases = BTreeMap::new();
    for result in raw["results"].as_array().into_iter().flatten() {
        for package in result["packages"].as_array().into_iter().flatten() {
            for issue in package["vulnerabilities"].as_array().into_iter().flatten() {
                if let Some(id) = issue["id"].as_str() {
                    let cves: BTreeSet<_> = issue["aliases"]
                        .as_array()
                        .into_iter()
                        .flatten()
                        .filter_map(V::as_str)
                        .chain(std::iter::once(id))
                        .filter(|s| s.starts_with("CVE-"))
                        .collect();
                    if cves.len() == 1 {
                        aliases.insert(id, *cves.first().unwrap());
                    }
                }
            }
        }
    }
    for item in items.as_array_mut().into_iter().flatten() {
        if let Some(primary) = item["id"].as_str().and_then(|id| aliases.get(id)) {
            item["canonical"] = json!(primary);
        }
    }
}

#[test]
fn preserves_distinct_paths() {
    let mut items = json!([{"id":"GHSA-demo","file":"D:/sample/a.lock • demo@2"}]);
    canonicalize(
        "osv-scanner",
        &json!({"results":[{"packages":[{"vulnerabilities":[{"id":"GHSA-demo","aliases":["CVE-2025-0001"]}]}]}]}),
        &mut items,
    );
    let grouped = group(
        Path::new("D:/sample"),
        &[
            json!({"name":"osv-scanner","items":items}),
            json!({"name":"trivy","items":[{"id":"CVE-2025-0001","file":"a.lock • demo@2"},{"id":"CVE-2025-0001","file":"b.lock • demo@2"}]}),
        ],
    );
    assert_eq!(grouped.len(), 2);
    assert_eq!(grouped[0]["tools"].as_array().unwrap().len(), 2);
}
