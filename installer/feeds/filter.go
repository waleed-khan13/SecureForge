package main

import (
	"encoding/json"
	"fmt"
	bolt "go.etcd.io/bbolt"
	"os"
	"strings"
)

func must(e error) {
	if e != nil {
		panic(e)
	}
}
func main() {
	if len(os.Args) != 3 {
		panic("input and fresh output database required")
	}
	src, e := bolt.Open(os.Args[1], 0600, &bolt.Options{ReadOnly: true})
	must(e)
	defer src.Close()
	if _, e = os.Stat(os.Args[2]); !os.IsNotExist(e) {
		panic("output exists")
	}
	dst, e := bolt.Open(os.Args[2], 0600, nil)
	must(e)
	defer dst.Close()
	must(src.View(func(in *bolt.Tx) error {
		return dst.Update(func(out *bolt.Tx) error {
			meta, e := out.CreateBucket([]byte("data-source"))
			must(e)
			details, e := out.CreateBucket([]byte("vulnerability"))
			must(e)
			ids := map[string]bool{}
			must(in.ForEach(func(n []byte, b *bolt.Bucket) error {
				if !strings.Contains(string(n), "::GitHub Security Advisory ") {
					return nil
				}
				source := in.Bucket([]byte("data-source")).Get(n)
				var origin struct{ ID string }
				must(json.Unmarshal(source, &origin))
				if origin.ID != "ghsa" {
					panic(origin.ID)
				}
				must(meta.Put(n, source))
				newBucket, e := out.CreateBucket(n)
				must(e)
				count := 0
				must(b.ForEach(func(p, v []byte) error {
					child, e := newBucket.CreateBucket(p)
					must(e)
					return b.Bucket(p).ForEach(func(id, record []byte) error {
						var x struct{ PatchedVersions, VendorIDs, VulnerableVersions, UnaffectedVersions []string }
						must(json.Unmarshal(record, &x))
						raw, e := json.Marshal(x)
						must(e)
						must(child.Put(id, raw))
						count++
						if ids[string(id)] {
							return nil
						}
						ids[string(id)] = true
						var old struct {
							VendorSeverity map[string]int
							CVSS           map[string]json.RawMessage
						}
						if data := in.Bucket([]byte("vulnerability")).Get(id); data != nil {
							must(json.Unmarshal(data, &old))
						}
						item := map[string]any{"Title": string(id), "Severity": "UNKNOWN"}
						if s, ok := old.VendorSeverity["ghsa"]; ok {
							item["Severity"] = []string{"UNKNOWN", "LOW", "MEDIUM", "HIGH", "CRITICAL"}[s]
							item["VendorSeverity"] = map[string]int{"ghsa": s}
						}
						if score, ok := old.CVSS["ghsa"]; ok {
							item["CVSS"] = map[string]json.RawMessage{"ghsa": score}
						}
						raw, e = json.Marshal(item)
						must(e)
						return details.Put(id, raw)
					})
				}))
				fmt.Println(string(n), count)
				return nil
			}))
			if len(ids) == 0 {
				panic("empty")
			}
			fmt.Println("Identifiers", len(ids))
			return nil
		})
	}))
}
