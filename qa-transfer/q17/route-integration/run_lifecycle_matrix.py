#!/usr/bin/env python3
"""Reuse exact accepted lifecycle APKs on the exact four Android versions, no build.
Run only after the API31 source run and all its tests succeed.
"""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path

EXPECTED={
    "app/build/outputs/apk/debug/app-debug.apk",
    "app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk",
}
CLASS="org.glukopapa.v3.m00.Q17FactLinkInstrumentedTest"
METHODS=[
    "q17ActualQ04RouteDisplaysAndRefreshesNativeDraft",
    "q17ActualPlatePauseResumeReadsFreshDraftAndClearsMissingProfile",
    "q17ActualPlateReadsRestoredDraftWithoutReplayingWrites",
    "q17ActualPlateWebViewDeniesExternalNavigationAndStorage",
]
RUNNER="org.glukopapa.v3.m00.q06qa.test/androidx.test.runner.AndroidJUnitRunner"
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def check_files(root,commit):
    require(re.fullmatch(r"[0-9a-f]{40}",commit),"invalid expected commit")
    found=(root/"evidence/commit.txt").read_text().strip()
    require(found==commit,"artifact source commit mismatch")
    entries={}
    for row in (root/"evidence/apk-sha256.txt").read_text().splitlines():
        m=re.fullmatch(r"([a-f0-9]{64})  (.+)",row)
        require(m is not None,"malformed digest line")
        h,path=m.groups()
        require(path in EXPECTED and path not in entries,"unexpected or duplicate APK")
        f=root/"qa-android"/path
        require(f.is_file() and not f.is_symlink(),"APK missing or symlink")
        require(hashlib.sha256(f.read_bytes()).hexdigest()==h,"APK digest mismatch")
        entries[path]=h
    require(set(entries)==EXPECTED,"APK pair incomplete")
    require({p.relative_to(root).as_posix() for p in root.rglob("*.apk")}==
            {"qa-android/"+p for p in EXPECTED},"extra APK")
    return entries
def adb(*args):
    return subprocess.check_output(["adb",*args],text=True).strip()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("artifact",type=Path)
    p.add_argument("commit")
    p.add_argument("api",type=int,choices=[31,34,35,36])
    p.add_argument("evidence",type=Path)
    p.add_argument("--verify-only",action="store_true")
    a=p.parse_args()
    hashes=check_files(a.artifact,a.commit)
    if a.verify_only:
        print(json.dumps(hashes));return
    require(adb("get-serialno").startswith("emulator-"),"not emulator")
    require(adb("shell","getprop","ro.kernel.qemu")=="1","not qemu")
    require(adb("shell","getprop","ro.build.version.sdk")==str(a.api),"API mismatch")
    a.evidence.mkdir(parents=True,exist_ok=False)
    (a.evidence/"apk-evidence.json").write_text(json.dumps({"commit":a.commit,"api":a.api,"sha256":hashes},indent=2))
    for path in sorted(EXPECTED, key=lambda n:"androidTest/" in n):
        subprocess.run(["adb","install",str(a.artifact/"qa-android"/path)],check=True)
    selected=[CLASS+"#"+m for m in METHODS]
    proc=subprocess.run(["adb","shell","am","instrument","-w","-r","-e","class",",".join(selected),RUNNER],
                        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    log=proc.stdout.replace("\r","")
    (a.evidence/"ordinary.log").write_text(log)
    print(log)
    require(proc.returncode==0,"instrumentation command failed")
    # Verify exact start/pass statuses. Reject skipped, duplicate, unexpected,
    # crashed or truncated cases, even if runner's final code is -1.
    status={};starts=[];passes=[]
    for line in log.splitlines():
        if line.startswith("INSTRUMENTATION_STATUS: "):
            k,sep,v=line[len("INSTRUMENTATION_STATUS: "):].partition("=")
            if sep: status[k]=v
        elif line.startswith("INSTRUMENTATION_STATUS_CODE: "):
            code=int(line.rsplit(" ",1)[-1])
            ident=status.get("class","")+"#"+status.get("test","")
            require(ident in selected,"unexpected instrumentation identity: "+ident)
            require(status.get("numtests")==str(len(selected)),"test count mismatch")
            if code==1:
                require(ident not in starts,"duplicate start")
                starts.append(ident)
            elif code==0:
                require(ident in starts and ident not in passes,"invalid pass")
                passes.append(ident)
            else: raise RuntimeError("non-pass instrumentation status: "+str(code))
            status={}
    require(sorted(starts)==sorted(selected) and sorted(passes)==sorted(selected),"incomplete test run")
    require(re.findall(r"^INSTRUMENTATION_CODE: (-?\d+)\s*$",log,re.M)==["-1"],"runner terminal status invalid")
    require(re.search(r"^OK \("+str(len(selected))+r" tests\)\s*$",log,re.M),"runner summary invalid")
    require("FAILURES!!!" not in log and "INSTRUMENTATION_FAILED" not in log,"failure marker")
    result={"status":"PASS","api":a.api,"passed":len(passes),"ids":passes}
    (a.evidence/"verified.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result))
if __name__=="__main__":main()
