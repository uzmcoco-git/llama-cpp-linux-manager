import contextlib
import hashlib
import importlib.machinery
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[1]/"llama-manager"
loader=importlib.machinery.SourceFileLoader("llama_manager",str(SOURCE))
spec=importlib.util.spec_from_loader(loader.name,loader)
m=importlib.util.module_from_spec(spec); loader.exec_module(m)
REAL_DOWNLOAD=m.download_model
REAL_INSTALL_BUILD=m.install_build
REAL_RUN=m.run

def asset(tag,name,data=b"test"):
    return {"name":name,"size":len(data),"digest":"sha256:"+hashlib.sha256(data).hexdigest(),
            "browser_download_url":f"https://github.com/ggml-org/llama.cpp/releases/download/{tag}/{name}"}

def release(tag,versions=("12.8","13.5"),vulkan=True):
    a=[]
    for ver in versions:
        n=f"llama-{tag}-bin-ubuntu-cuda-{ver}-x64.tar.gz"
        a.extend([asset(tag,n),asset(tag,"cudart-"+n)])
    if vulkan: a.append(asset(tag,f"llama-{tag}-bin-ubuntu-vulkan-x64.tar.gz"))
    return {"tag_name":tag,"assets":a}

def gpu(idx,name,uuid,cc,driver,memory):
    return dict(index=idx,name=name,uuid=uuid,compute_capability=cc,driver=driver,
                driver_version=".".join(map(str,driver)),memory_mib=memory)

LEGACY=gpu(0,"GeForce MX150","GPU-0123abcd",(6,1),(580,196,7),2048)
MODERN=gpu(1,"GeForce RTX 4060","GPU-4567abcd",(8,9),(580,65,6),8192)


class CompatibilityTests(unittest.TestCase):
    def test_pascal_cuda_12_only(self):
        self.assertTrue(m.cuda_eligible(LEGACY,"12.8"))
        self.assertFalse(m.cuda_eligible(LEGACY,"13.5"))

    def test_modern_driver(self):
        self.assertTrue(m.cuda_eligible(MODERN,"12.8"))
        self.assertTrue(m.cuda_eligible(MODERN,"13.5"))
        self.assertFalse(m.cuda_eligible(dict(MODERN,driver=(575,0,0)),"13.5"))
        self.assertFalse(m.cuda_eligible(dict(MODERN,driver=(510,0,0)),"12.8"))
        self.assertFalse(m.cuda_eligible(dict(MODERN,compute_capability=(3,5)),"12.8"))

    def test_catalog_selects_newest_matching_pairs(self):
        bad=release("b200"); bad["assets"][1]["digest"]=None
        invalid=release("b300"); invalid["assets"][2]["browser_download_url"]="https://untrusted.invalid/file"
        invalid["assets"][0]["digest"]=None
        result=m.release_catalog([release("b100"),bad,invalid])
        self.assertEqual(result["cuda-12.8"]["tag"],"b100")
        self.assertEqual(result["cuda-13.5"]["tag"],"b200")
        self.assertEqual(result["vulkan"]["tag"],"b300")
        self.assertEqual(len(result["cuda-12.8"]["assets"]),2)

    def test_missing_runtime_and_wrong_arch_excluded(self):
        r=release("b101",("12.8",),False); r["assets"].pop()
        r["assets"].append(asset("b101","llama-b101-bin-ubuntu-vulkan-arm64.tar.gz"))
        self.assertEqual(m.release_catalog([r]),{})

    def test_choices_per_card_and_vulkan(self):
        choices=m.backend_choices([LEGACY,MODERN],m.release_catalog([release("b101")]),True)
        available={(o["backend"],o.get("gpu_index")) for o in choices if o["available"]}
        self.assertEqual(available,{("cuda-12.8",0),("cuda-12.8",1),("cuda-13.5",1),("vulkan",None)})
        choices=m.backend_choices([],m.release_catalog([release("b101")]),False)
        self.assertFalse(choices[0]["available"])

    def test_gpu_query_parser(self):
        output="0, NVIDIA GeForce MX150, GPU-0123abcd, 6.1, 580.196.07, 2048\n"
        with patch.object(m.shutil,"which",return_value="/usr/bin/nvidia-smi"),patch.object(m,"run",return_value=subprocess.CompletedProcess([],0,output,"")):
            self.assertEqual(m.gpus()[0]["compute_capability"],(6,1))
            self.assertEqual(m.gpus()[0]["memory_mib"],2048)

    def test_exact_selection_rejects_incompatible_gpu(self):
        packages=m.release_catalog([release("b101")])
        choices=m.backend_choices([LEGACY,MODERN],packages,True)
        with patch.object(m,"options",return_value=([LEGACY,MODERN],packages,choices)):
            selected,_=m.choose_backend("cuda-13.5",1)
            self.assertEqual(selected["gpu_uuid"],MODERN["uuid"])
            with self.assertRaisesRegex(m.Error,"unavailable"): m.choose_backend("cuda-13.5",0)


class ArchiveTests(unittest.TestCase):
    def test_checksum_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            target=Path(t)/"archive"
            a={"url":"https://github.com/example","size":4,"sha256":"0"*64}
            with patch.object(m.urllib.request,"urlopen",return_value=io.BytesIO(b"test")):
                with self.assertRaisesRegex(m.Error,"mismatch"): m.fetch_asset(a,target)

    def fixture(self,folder,name="llama-b101/llama-server",target=None):
        a=folder/"a.tgz"
        with tarfile.open(a,"w:gz") as f:
            info=tarfile.TarInfo(name)
            if target is None:
                info.size=4; info.mode=0o755; f.addfile(info,io.BytesIO(b"test"))
            else:
                info.type=tarfile.SYMTYPE; info.linkname=target; f.addfile(info)
        return a

    def test_archive_extraction(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); d=p/"dest"; d.mkdir()
            m.extract_archive(self.fixture(p),d)
            self.assertEqual((d/"llama-server").read_bytes(),b"test")
            self.assertTrue((d/"llama-server").stat().st_mode & 0o100)

    def test_archive_path_escape_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); d=p/"dest"; d.mkdir()
            with self.assertRaisesRegex(m.Error,"Unsafe archive path"):
                m.extract_archive(self.fixture(p,"root/../../outside"),d)
            self.assertFalse((p/"outside").exists())

    def test_archive_symlink_escape_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); d=p/"dest"; d.mkdir()
            with self.assertRaisesRegex(m.Error,"Unsafe archive symlink"):
                m.extract_archive(self.fixture(p,"root/bad","../../outside"),d)

    def test_safe_relative_symlink(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); d=p/"dest"; d.mkdir(); a=p/"a.tgz"
            with tarfile.open(a,"w:gz") as f:
                info=tarfile.TarInfo("root/lib.so.1"); info.size=4; f.addfile(info,io.BytesIO(b"data"))
                info=tarfile.TarInfo("root/lib.so"); info.type=tarfile.SYMTYPE; info.linkname="lib.so.1"; f.addfile(info)
            m.extract_archive(a,d)
            self.assertEqual((d/"lib.so").read_bytes(),b"data")

    def test_atomic_install_and_cached_manifest(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); builds=p/"builds"; a=self.fixture(p)
            data=a.read_bytes()
            record={"backend":"vulkan","tag":"b101","assets":[
                {"name":"fixture.tar.gz","url":"https://github.com/mock","sha256":hashlib.sha256(data).hexdigest(),"size":len(data)}
            ]}
            with patch.object(m,"BUILDS",builds),patch.object(m.urllib.request,"urlopen",return_value=io.BytesIO(data)):
                target=REAL_INSTALL_BUILD(record)
                self.assertEqual((target/"llama-server").read_bytes(),b"test")
                self.assertEqual(REAL_INSTALL_BUILD(record),target)
                with self.assertRaisesRegex(m.Error,"metadata differs"):
                    REAL_INSTALL_BUILD(dict(record,assets=[]))

    def test_atomic_install_checksum_failure_leaves_no_build(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); builds=p/"builds"
            record={"backend":"vulkan","tag":"b101","assets":[
                {"name":"fixture.tar.gz","url":"https://github.com/mock","sha256":"0"*64,"size":4}
            ]}
            with patch.object(m,"BUILDS",builds),patch.object(m.urllib.request,"urlopen",return_value=io.BytesIO(b"test")):
                with self.assertRaisesRegex(m.Error,"mismatch"): REAL_INSTALL_BUILD(record)
                self.assertFalse((builds/"vulkan"/"b101").exists())

    def test_unit_escaping(self):
        self.assertEqual(m.unit_quote('a% $ "b"'),'"a%% $$ \\"b\\""')
        with self.assertRaisesRegex(m.Error,"Unsafe"): m.unit_quote("bad\ncommand")


class ManagerTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)
        app=self.root/"data"
        for k,v in dict(HOME=self.root,ROOT=app,SERVICE=self.root/"units"/m.UNIT,BUILDS=app/"builds",
          DEST=self.root/"bin"/"llama-manager",MODELS=app/"models",CONFIG=app/"config.json",
          PREVIOUS=app/"previous.json",INDEX=app/"models.json",HISTORY=app/"benchmarks.jsonl").items():
            self.mock(k,v)
        self.active=False; self.enabled=False; self.busy=False; self.fail_health=False
        self.port_busy=False; self.external=False; self.calls=[]
        self.packages=m.release_catalog([release("b101")])
        self.mock("guard",lambda:None); self.mock("run",self.fake_run)
        self.mock("gpus",lambda:[LEGACY,MODERN]); self.mock("catalog",lambda:self.packages)
        self.mock("options",lambda:([LEGACY,MODERN],self.packages,m.backend_choices([LEGACY,MODERN],self.packages,True)))
        self.mock("port_free",lambda port:not self.port_busy)
        self.mock("api",self.fake_api); self.mock("wait_health",self.fake_health)
        self.mock("download_model",self.fake_download)
        self.mock("install_build",self.fake_build)
        self.mock("memory_rss",lambda:128); self.mock("nvidia_metrics",lambda:[])
        self.mock("confirm",lambda prompt:True)

    def mock(self,name,value):
        p=patch.object(m,name,value);p.start();self.addCleanup(p.stop)

    def fake_build(self,record):
        d=m.build_root(record["backend"],record["tag"]); d.mkdir(parents=True,exist_ok=True)
        b=d/"llama-server"; b.write_text("#!/bin/sh\nexit 0\n");b.chmod(0o755)
        return d

    def fake_run(self,*cmd,check=True,capture=True,env=None):
        cmd=tuple(map(str,cmd));self.calls.append(cmd)
        def rr(code=0,out="",err=""):
            if code and check: raise m.Error("mock failure: "+str(cmd))
            return subprocess.CompletedProcess(cmd,code,out,err)
        if cmd[0]=="systemctl":
            op=cmd[2]
            if op=="show-environment": return rr()
            if op=="is-active": return rr(0 if self.active else 1)
            if op=="is-enabled": return rr(0 if self.enabled else 1)
            if op=="show":
                fragment="/etc/systemd/user/external.service" if self.external else str(m.SERVICE) if m.SERVICE.exists() else ""
                return rr(0,"FragmentPath="+fragment+"\nDropInPaths=\n")
            if op=="start": self.active=True;return rr()
            if op=="stop": self.active=False;return rr()
            if op=="enable": self.enabled=True;return rr()
            if op=="disable":
                self.enabled=False
                if "--now" in cmd: self.active=False
                return rr()
            if op=="daemon-reload": return rr()
        if cmd[-1]=="--list-devices":
            return rr(0," CUDA0: NVIDIA verified" if "cuda-" in cmd[0] else " Vulkan0: Intel\n Vulkan1: NVIDIA verified")
        if cmd[-1]=="--version": return rr(0,"build: test")
        if cmd[-1]=="--help": return rr(0,"--sleep-idle-seconds")
        raise AssertionError(cmd)

    def fake_download(self,ident):
        data=b"GGUF"+ident.encode(); sha=hashlib.sha256(data).hexdigest()
        m.MODELS.mkdir(parents=True,exist_ok=True); (m.MODELS/(sha+".gguf")).write_bytes(data)
        index=m.installed_index();index[ident]={"sha256":sha,"size":len(data),"filename":"test.gguf"}
        m.atomic_json(m.INDEX,index)

    def fake_api(self,cfg,path,data=None,timeout=10):
        if path=="/health": return {"status":"ok" if self.active else "loading"}
        if path=="/props": return {"sleeping":False}
        if path.startswith("/slots"): return [{"is_processing":self.busy}]
        if path=="/tokenize": return {"tokens":list(range(6000))}
        if path=="/completion":
            return {"timings":{"cache_n":0,"prompt_n":len(data["prompt"]),"predicted_n":data["n_predict"],
                              "prompt_per_second":100,"predicted_per_second":10,"prompt_ms":10000,"predicted_ms":6400}}
        raise AssertionError(path)

    def fake_health(self,*args,**kwargs):
        if self.fail_health:
            self.fail_health=False;raise m.Error("mock startup failure")
        if not self.active: raise m.Error("mock inactive")

    def cli(self,*args,error=None):
        with contextlib.redirect_stdout(io.StringIO()) as out,contextlib.redirect_stderr(io.StringIO()):
            if error:
                with self.assertRaisesRegex(m.Error,error): m.main(list(args))
            else: self.assertEqual(m.main(list(args)),0)
        return out.getvalue()

    def install(self):
        self.cli("--install",m.DEFAULT["model"],"--backend","cuda-12.8","--gpu","0")

    def test_install_cuda_and_owned_unit(self):
        self.install(); cfg=m.settings()
        self.assertTrue(self.active); self.assertTrue(self.enabled)
        self.assertEqual(cfg["backend"],"cuda-12.8")
        self.assertEqual(cfg["gpu_uuid"],LEGACY["uuid"])
        self.assertIn(b'CUDA_VISIBLE_DEVICES=GPU-0123abcd',m.SERVICE.read_bytes())
        self.assertIn(b'"--host" "127.0.0.1"',m.SERVICE.read_bytes())
        self.assertTrue(m.DEST.is_file())
        self.cli("--install"); self.assertEqual(m.settings(),cfg)
        self.assertEqual(json.loads(self.cli("--status","--json"))["backend"],"cuda-12.8")

    def test_switch_cuda_vulkan_rollback(self):
        self.install(); orig=m.settings()
        self.cli("--set-backend","vulkan","--device","Vulkan1")
        self.assertEqual(m.settings()["device"],"Vulkan1")
        self.assertNotIn(b"CUDA_VISIBLE_DEVICES",m.SERVICE.read_bytes())
        self.cli("--rollback");self.assertEqual(m.settings(),orig)

    def test_cross_build_benchmark_comparison(self):
        self.install(); self.cli("--test","--json")
        self.packages=m.release_catalog([release("b102")]);self.cli("--update")
        r=json.loads(self.cli("--test","--compare","--json"))
        self.assertEqual(r["comparison"]["prompt_per_second_percent"],0)
        self.cli("--set-backend","vulkan","--device","Vulkan1")
        r=json.loads(self.cli("--test","--compare","--json"))
        self.assertIsNone(r["comparison"])

    def test_vulkan_software_device_not_offered(self):
        self.install()
        cfg=m.settings();record=self.packages["vulkan"];self.fake_build(record)
        cfg.update(backend="vulkan",gpu_uuid="",device="Vulkan0")
        def fake(*cmd,**kw): return subprocess.CompletedProcess(cmd,0," Vulkan0: llvmpipe (software rasterizer)","")
        with patch.object(m,"run",fake):
            with self.assertRaisesRegex(m.Error,"No usable Vulkan"): m.probe_devices(cfg)

    def test_wrong_device_preserves_running_service(self):
        self.install(); old=m.CONFIG.read_bytes()
        self.cli("--set-backend","vulkan","--device","Vulkan99",error="not detected")
        self.assertEqual(m.CONFIG.read_bytes(),old);self.assertTrue(self.active)

    def test_busy_or_failed_switch_restores(self):
        self.install(); old=m.CONFIG.read_bytes(); raw=m.SERVICE.read_bytes()
        self.busy=True;self.cli("--set-backend","vulkan","--device","Vulkan0",error="busy")
        self.busy=False;self.fail_health=True
        self.cli("--set-backend","vulkan","--device","Vulkan0",error="prior files restored")
        self.assertTrue(self.active);self.assertEqual(m.CONFIG.read_bytes(),old)
        self.assertEqual(m.SERVICE.read_bytes(),raw)

    def test_update_and_rollback(self):
        self.install();self.packages=m.release_catalog([release("b102")])
        self.cli("--update");self.assertEqual(m.settings()["build"],"b102")
        self.cli("--rollback");self.assertEqual(m.settings()["build"],"b101")

    def test_stopped_state_update_and_configuration(self):
        self.install();self.cli("--stop");self.assertFalse(self.active)
        self.cli("--set-context","8192");self.assertFalse(self.active);self.assertFalse(self.enabled)
        self.packages=m.release_catalog([release("b102")]); self.cli("--update")
        self.assertFalse(self.active);self.assertEqual(m.settings()["build"],"b102")
        self.cli("--start");self.assertTrue(self.active)

    def test_port_conflict_no_install(self):
        self.port_busy=True
        self.cli("--install",m.DEFAULT["model"],"--backend","cuda-12.8","--gpu","0",error="occupied")
        self.assertFalse(m.SERVICE.exists());self.assertFalse(m.CONFIG.exists())

    def test_external_unit_and_override_rejected(self):
        m.SERVICE.parent.mkdir(parents=True);m.SERVICE.write_text("[Service]\nExecStart=/bin/true\n")
        self.cli("--install",m.DEFAULT["model"],"--backend","cuda-12.8","--gpu","0",error="External")
        self.cli("--uninstall",error="External")
        self.assertIn("/bin/true",m.SERVICE.read_text())

    def test_external_fragment_rejected(self):
        self.external=True
        self.cli("--install",m.DEFAULT["model"],"--backend","cuda-12.8","--gpu","0",error="different systemd")
        self.assertFalse(m.SERVICE.exists())

    def test_model_switch_and_export(self):
        self.install(); other=m.PRESETS["Qwen3.5 2B"]
        self.cli("--set-model",other);self.assertEqual(m.settings()["model"],other)
        target=self.root/"saved.json";self.cli("--export-config",str(target))
        self.cli("--set-context","8192");self.cli("--import-config",str(target))
        self.assertEqual(m.settings()["context"],4096)

    def test_model_download_checksum(self):
        ident=m.DEFAULT["model"]; data=b"GGUFverified"
        info=dict(filename="mock.gguf",revision="a"*40,sha256="0"*64,size=len(data),url="https://huggingface.co/mock")
        with patch.object(m,"resolve_model",return_value=info),patch.object(m.urllib.request,"urlopen",return_value=io.BytesIO(data)):
            with self.assertRaisesRegex(m.Error,"checksum"): REAL_DOWNLOAD(ident)
        self.assertEqual(list(m.MODELS.glob("*.gguf")),[])

    def test_model_download_success(self):
        ident=m.DEFAULT["model"];data=b"GGUFverified"
        info=dict(filename="mock.gguf",revision="a"*40,sha256=hashlib.sha256(data).hexdigest(),size=len(data),url="https://huggingface.co/mock")
        with patch.object(m,"resolve_model",return_value=info),patch.object(m.urllib.request,"urlopen",return_value=io.BytesIO(data)):
            REAL_DOWNLOAD(ident)
        self.assertEqual(m.model_path(ident).read_bytes(),data)

    def test_benchmark_comparison_and_limit(self):
        self.install();self.cli("--test","--json")
        r=json.loads(self.cli("--test","--compare","--json"))
        self.assertEqual(r["comparison"]["prompt_per_second_percent"],0)
        self.cli("--test","--prompt","4096",error="exceed context")
        self.assertEqual(len(m.HISTORY.read_text().splitlines()),2)

    def test_dry_run_and_invalid_settings(self):
        self.cli("--install","--dry-run"); self.assertFalse(m.ROOT.exists())
        self.install(); cfg=m.CONFIG.read_bytes()
        self.cli("--set-context","99999",error="Invalid context")
        self.cli("--set-params","batch=1","ubatch=8",error="ubatch")
        self.assertEqual(m.CONFIG.read_bytes(),cfg)

    def test_uninstall_confirm_and_other_files(self):
        self.install(); unrelated=self.root/"llama-server.service";unrelated.write_text("preserve")
        with patch.object(m,"confirm",return_value=False): self.cli("--uninstall")
        self.assertTrue(m.CONFIG.exists())
        self.cli("--uninstall");self.assertFalse(m.ROOT.exists())
        self.assertFalse(m.SERVICE.exists());self.assertFalse(m.DEST.exists());self.assertTrue(unrelated.exists())

    def test_remove_active_and_rollback_guard(self):
        self.install(); orig=m.settings()["model"]
        self.cli("--remove-model",orig,error="active model")
        other=m.PRESETS["Qwen3.5 2B"];self.cli("--set-model",other)
        self.cli("--remove-model",orig,error="rollback")

if __name__=="__main__": unittest.main(verbosity=2)
