using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
class Check {
 static int Main(){
 var buf=new byte[1048576];
 for(int i=0;i<Manifest.Files.Length;i++){
 string n=Manifest.Files[i];
 var p=Path.Combine("work/compact/bundle",n);
 using(var a=File.OpenRead(p))using(var sha=SHA256.Create()){
 if(BitConverter.ToString(sha.ComputeHash(a)).Replace("-","")!=Manifest.Hashes[i])return 1;
 }
 if(n.EndsWith("zip")){
 using(var z=ZipFile.OpenRead(p))using(var orig=ZipFile.OpenRead(Path.Combine("work/portable/in",n))){
 if(z.Entries.Count!=orig.Entries.Count)return 2;
 foreach(var f in z.Entries){
 var old=orig.GetEntry(f.FullName);
 if(old==null||old.Length!=f.Length)return 3;
 using(var a=f.Open())using(var b=old.Open())using(var sha=SHA256.Create()){
 if(!sha.ComputeHash(a).SequenceEqual(sha.ComputeHash(b)))return 4;
 }
 }
 Console.WriteLine(n+" identical entries "+z.Entries.Count);
 }
 }
 }
 Console.WriteLine("All payloads verified");
 return 0;
 }
}
