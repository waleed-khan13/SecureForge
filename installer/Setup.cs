using System;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Drawing;
using Microsoft.Win32;
using System.Linq;
[assembly: System.Reflection.AssemblyTitle("SecureForge Setup")]
[assembly: System.Reflection.AssemblyProduct("SecureForge")]
[assembly: System.Reflection.AssemblyCompany("SecureForge contributors")]
[assembly: System.Reflection.AssemblyCopyright("Copyright 2026 SecureForge contributors")]
[assembly: System.Reflection.AssemblyVersion("0.4.0.0")]
[assembly: System.Reflection.AssemblyFileVersion("0.4.0.0")]
[assembly: System.Reflection.AssemblyInformationalVersion("0.4.0")]
class Setup {
 static string source=AppDomain.CurrentDomain.BaseDirectory, home=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"SecureForge4");
 static string label="SecureForge Desktop 0.4 Web24", key=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\SecureForge4";
 static string shortcut=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"SecureForge 0.4.lnk");
 static string self=Application.ExecutablePath, log=Path.Combine(Path.GetTempPath(),"SecureForge4-setup.log");
 static bool silent;
 static Form form;
 static Label status;
 static ProgressBar bar;
 static int result;
 static void Log(string line){
  for(int i=0;i<5;i++){
   try{File.AppendAllText(log,line);return;}
   catch(IOException){System.Threading.Thread.Sleep(60);}
   catch(UnauthorizedAccessException){return;}
  }
 }
 static void Say(string s,int percent){Log(DateTime.Now.ToString("s")+"  "+s+Environment.NewLine);if(!silent)form.Invoke((Action)(()=>{status.Text=s;bar.Value=percent;}));}
 static string Digest(string file){using(var stream=File.OpenRead(file))using(var hash=SHA256.Create())return BitConverter.ToString(hash.ComputeHash(stream)).Replace("-","");}
 static void Extract(string file,string dest,int start,int end){
  using(var zip=ZipFile.OpenRead(file)){
    int i=0,prev=-1;
    foreach(var e in zip.Entries){
     var p=Path.GetFullPath(Path.Combine(dest,e.FullName.Replace('/','\\')));
     if(!p.StartsWith(dest+"\\",StringComparison.OrdinalIgnoreCase)||e.FullName.Contains(":"))throw new Exception("Unsafe package path.");
     Directory.CreateDirectory(Path.GetDirectoryName(p));
     if(e.Name!="")e.ExtractToFile(p,false);
     int current=start+(end-start)*++i/zip.Entries.Count;
     if(current!=prev){Say("Installing "+Path.GetFileNameWithoutExtension(file)+"  ("+current+"%)",current);prev=current;}
    }
  }
 }
 static bool WebView(string dir){
  var probe=new ProcessStartInfo(Path.Combine(dir,"SecureForge.exe"),"--check-webview"){WorkingDirectory=dir,UseShellExecute=false,CreateNoWindow=true};
  using(var p=Process.Start(probe)){return p.WaitForExit(30000)&&p.ExitCode==0;}
 }
 static void Link(){
  var t=Type.GetTypeFromProgID("WScript.Shell");dynamic shell=Activator.CreateInstance(t);
  dynamic sh=shell.CreateShortcut(shortcut);
  sh.TargetPath=Path.Combine(home,"SecureForge.exe");sh.WorkingDirectory=home;sh.Description=label;sh.Save();
 }
#if OFFICIAL_VC
 static bool RuntimeReady(){
  foreach(var dll in new[]{"vcruntime140.dll","vcruntime140_1.dll","vcruntime140_threads.dll","msvcp140.dll","concrt140.dll"}){
   string path=Path.Combine(Environment.SystemDirectory,dll);
   if(!File.Exists(path))return false;
   var v=FileVersionInfo.GetVersionInfo(path);
   if(new Version(v.FileMajorPart,v.FileMinorPart,v.FileBuildPart,v.FilePrivatePart)<new Version(14,52,37025,0))return false;
  }
  return true;
 }
#endif
 static void Install(){
  if(!Environment.Is64BitOperatingSystem)throw new Exception("Windows x64 is required.");
  if(Directory.Exists(home))throw new Exception("SecureForge 0.4 is already installed. Remove the existing build before reinstalling. Saved reports are preserved.");
  if(new DriveInfo(Path.GetPathRoot(home)).AvailableFreeSpace<8500000000L)throw new Exception("At least 8.5 GB free disk space is required.");
  var names=Manifest.Files;
  for(int i=0;i<names.Length;i++){Say("Checking "+names[i],i*3);string path=Path.Combine(source,names[i]);if(!File.Exists(path)||Digest(path)!=Manifest.Hashes[i])throw new Exception("Missing or damaged file: "+names[i]);}
  var dir=Path.Combine(Path.GetDirectoryName(home),"sf-"+Guid.NewGuid().ToString("N").Substring(0,16));
  if(Directory.Exists(dir))throw new IOException("Staging folder already exists.");
  Directory.CreateDirectory(dir);
  try{
   Extract(Path.Combine(source,"scanners.zip"),dir,12,55);
   Extract(Path.Combine(source,"runtime.zip"),dir,55,89);
   Extract(Path.Combine(source,"app.zip"),dir,89,94);
#if OFFICIAL_VC
   Say("Checking Microsoft Visual C++ x64 runtime",94);
   if(!RuntimeReady()){
    var vc=new ProcessStartInfo(Path.Combine(source,"vc_redist.x64.exe"),"/install /quiet /norestart"){UseShellExecute=true,Verb="runas",WorkingDirectory=Environment.SystemDirectory};
    using(var child=Process.Start(vc)){
     if(!child.WaitForExit(360000))throw new Exception("Visual C++ setup is still running. Wait for it to finish before retrying.");
     Log("Microsoft Visual C++ x64 exit "+child.ExitCode+Environment.NewLine);
     if(child.ExitCode==3010)throw new Exception("Restart Windows, then run SecureForge setup again.");
     if((child.ExitCode!=0 && child.ExitCode!=1638)||!RuntimeReady())throw new Exception("Visual C++ x64 runtime verification failed. Setup exit "+child.ExitCode);
    }
   }
#else
   // PHP 8.6 requires the matching VC 14.52 runtime even on fresh Windows images.
   foreach(var dll in new[]{"vcruntime140.dll","vcruntime140_1.dll","vcruntime140_threads.dll","msvcp140.dll"})
    File.Copy(Path.Combine(dir,@"tools\cppcheck\PFiles\System64",dll),Path.Combine(dir,@"tools\phpstan\runtime",dll));
#endif
   if(!WebView(dir)){
    Say("Installing Microsoft WebView2",95);
    var setup=new ProcessStartInfo(Path.Combine(source,"WebView2.exe"),"/silent /install"){UseShellExecute=false,CreateNoWindow=true};
    using(var p=Process.Start(setup)){if(!p.WaitForExit(240000)||!WebView(dir))throw new Exception("WebView2 installation could not be verified. Install the included Microsoft runtime, then retry setup.");}
   }
   Say("Preparing your workspace",97);
   foreach(var f in new[]{"reports","work","work/cargo"})Directory.CreateDirectory(Path.Combine(dir,f));
   File.Copy(self,Path.Combine(dir,"Uninstall.exe"));
   File.WriteAllText(Path.Combine(dir,".sf4-installed"),"SecureForge-0.4");
   Directory.Move(dir,home);
   Link();
   using(var r=Registry.CurrentUser.CreateSubKey(key)){
    r.SetValue("DisplayName",label);r.SetValue("DisplayVersion","0.4.0");r.SetValue("InstallLocation",home);r.SetValue("DisplayIcon",Path.Combine(home,"SecureForge.exe"));r.SetValue("UninstallString","\""+Path.Combine(home,"Uninstall.exe")+"\" /remove");
    r.SetValue("NoModify",1,RegistryValueKind.DWord);r.SetValue("NoRepair",1,RegistryValueKind.DWord);
   }
   Say("Installed. Open SecureForge 0.4 from Start.",100);
  }finally{if(Directory.Exists(dir)&&Path.GetFileName(dir).StartsWith("sf-"))Directory.Delete(dir,true);}
 }
 static void Remove(){
  if(!File.Exists(Path.Combine(home,".sf4-installed"))||File.ReadAllText(Path.Combine(home,".sf4-installed"))!="SecureForge-0.4")throw new Exception("Installation marker missing.");
  if(!silent && MessageBox.Show("Remove the app and bundled tools? Reports and working files will be kept.",label,MessageBoxButtons.YesNo)!=DialogResult.Yes)return;
  if(Path.GetDirectoryName(self).Equals(home,StringComparison.OrdinalIgnoreCase)){
    var copy=Path.Combine(Path.GetTempPath(),"sf4-remove-"+Guid.NewGuid().ToString("N")+".exe"); File.Copy(self,copy);Process.Start(copy,"/remove /quiet");return;
  }
  System.Threading.Thread.Sleep(1200);
  foreach(var d in new[]{"tools","runtime","src","rules","cache","fixtures","integrations","work/advisory-db"}){
    var p=Path.GetFullPath(Path.Combine(home,d));
    if(!p.StartsWith(home+"\\",StringComparison.OrdinalIgnoreCase))throw new Exception("Invalid path.");
    if(Directory.Exists(p))Directory.Delete(p,true);
  }
  foreach(string f in new[]{"SecureForge.exe","Uninstall.exe","README.md","trust.json","catalog.json",".sf4-installed"})File.Delete(Path.Combine(home,f));
  File.Delete(shortcut);Registry.CurrentUser.DeleteSubKeyTree(key,false);
  Directory.Move(home,home+"-saved-"+DateTime.Now.ToString("yyyyMMddHHmmss"));
 }
 static void Do(bool remove){try{if(remove)Remove();else Install();}catch(Exception e){result=1;Log(e.ToString()+Environment.NewLine);if(!silent)MessageBox.Show(e.Message,label);}}
#if PUBLIC_TERMS
 static bool AcceptTerms(){
  string terms;
  using(var stream=typeof(Setup).Assembly.GetManifestResourceStream("DistributionTerms.txt")){
   if(stream==null)return false;
   using(var reader=new StreamReader(stream))terms=reader.ReadToEnd();
  }
  if(string.IsNullOrWhiteSpace(terms))return false;
  using(var dialog=new Form{Text=label+" | Distribution terms",ClientSize=new Size(670,480),StartPosition=FormStartPosition.CenterScreen,Font=new Font("Segoe UI",10),MinimumSize=new Size(620,410)}){
   var text=new TextBox{ReadOnly=true,Multiline=true,ScrollBars=ScrollBars.Vertical,Text=terms,Bounds=new Rectangle(16,16,638,350),Anchor=AnchorStyles.Top|AnchorStyles.Bottom|AnchorStyles.Left|AnchorStyles.Right};
   var agree=new CheckBox{Text="I have read and agree to the distribution terms above.",Bounds=new Rectangle(16,375,580,36),Anchor=AnchorStyles.Left|AnchorStyles.Bottom};
   var cancel=new Button{Text="Cancel",DialogResult=DialogResult.Cancel,Bounds=new Rectangle(390,425,120,36),Anchor=AnchorStyles.Bottom|AnchorStyles.Right};
   var next=new Button{Text="Continue",DialogResult=DialogResult.OK,Enabled=false,Bounds=new Rectangle(530,425,124,36),Anchor=AnchorStyles.Bottom|AnchorStyles.Right};
   agree.CheckedChanged+=(sender,e)=>next.Enabled=agree.Checked;
   dialog.CancelButton=cancel;
   dialog.Controls.AddRange(new Control[]{text,agree,cancel,next});
   return dialog.ShowDialog()==DialogResult.OK && agree.Checked;
  }
 }
#endif
 [STAThread] static int Main(string[] args){
  AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling",false);AppContext.SetSwitch("Switch.System.IO.BlockLongPaths",false);
  silent=args.Contains("/quiet");bool rm=args.Contains("/remove");
#if PUBLIC_TERMS
  if(!rm && silent)return 1602;
  if(!rm && !AcceptTerms())return 1602;
#endif
  if(silent||rm){Do(rm);return result;}
  Application.EnableVisualStyles();
  form=new Form{Text=label,ClientSize=new Size(500,205),StartPosition=FormStartPosition.CenterScreen,MaximizeBox=false,FormBorderStyle=FormBorderStyle.FixedDialog,Font=new Font("Segoe UI",10)};
  form.Controls.Add(new Label{Text="SecureForge",Font=new Font("Segoe UI",19,FontStyle.Bold),Bounds=new Rectangle(25,16,440,45)});
  status=new Label{Text="Install the desktop app and 24 checks for this user. 8.5 GB free space required.",Bounds=new Rectangle(27,66,443,48)};
  bar=new ProgressBar{Bounds=new Rectangle(28,122,444,8)};
  var button=new Button{Text="Install",Bounds=new Rectangle(345,150,127,36)};
  form.Controls.AddRange(new Control[]{status,bar,button});
  button.Click+=async(s,e)=>{button.Enabled=false;form.ControlBox=false;await Task.Run(()=>Do(false));form.ControlBox=true;if(result==0)MessageBox.Show("Ready. Find SecureForge 0.4 in Start.",label);form.Close();};
  Application.Run(form);return result;
 }
}
