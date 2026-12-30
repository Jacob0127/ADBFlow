"""Read-only Windows resource audit plus a cleaned QA-owned symlink probe.

This script never changes host security policy, services, accounts, disks or VMs.
It writes only the explicitly requested JSON evidence file in the QA worktree.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def run(argv: list[str], *, timeout: int = 20) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, check=False)


def whoami_audit() -> dict[str, Any]:
    exe = shutil.which("whoami") or "whoami"
    user_cp = run([exe, "/user", "/fo", "csv", "/nh"])
    group_cp = run([exe, "/groups", "/fo", "csv", "/nh"])
    priv_cp = run([exe, "/priv", "/fo", "csv", "/nh"])
    result: dict[str, Any] = {
        "whoami_user_rc": user_cp.returncode,
        "whoami_groups_rc": group_cp.returncode,
        "whoami_privileges_rc": priv_cp.returncode,
    }
    try:
        user_text = user_cp.stdout.decode("mbcs", errors="replace")
        rows = list(csv.reader(io.StringIO(user_text)))
        identity = rows[0][0] if rows and rows[0] else ""
        result["account_name"] = identity.rsplit("\\", 1)[-1] if identity else "UNKNOWN"
    except Exception:
        result["account_name"] = "UNKNOWN"
    groups = []
    admin_deny_only = False
    integrity = None
    for row in csv.reader(io.StringIO(group_cp.stdout.decode("mbcs", errors="replace"))):
        if not row:
            continue
        name = row[0].lower()
        lowered = [item.lower() for item in row]
        if "administrators" in name:
            deny = any("deny only" in item or "仅用于拒绝" in item for item in lowered)
            groups.append({"name": "BUILTIN\\Administrators", "present": True, "deny_only": deny})
            admin_deny_only = admin_deny_only or deny
        if row[0].lower().startswith("mandatory label") or "mandatory level" in row[0].lower():
            integrity = row[0].rsplit(chr(92), 1)[-1]
    privileges = []
    for row in csv.reader(io.StringIO(priv_cp.stdout.decode("mbcs", errors="replace"))):
        if row and row[0].startswith("Se"):
            privileges.append({"name": row[0], "state": row[-1] if len(row) > 1 else "UNKNOWN"})
    result.update({
        "groups_of_interest": groups,
        "administrators_deny_only": admin_deny_only,
        "integrity_level": integrity or "UNKNOWN",
        "privilege_names_and_states": privileges,
        "se_create_symbolic_link_privilege_present": any(item["name"] == "SeCreateSymbolicLinkPrivilege" for item in privileges),
        "elevated_admin_token_observed": any(item["name"] == "BUILTIN\\Administrators" and not item["deny_only"] for item in groups),
    })
    return result


def registry_state() -> dict[str, Any]:
    if os.name != "nt":
        return {"platform": "not-windows"}
    import winreg

    paths = {
        "current_user_app_model_unlock": (r"Software\Microsoft\Windows\CurrentVersion\AppModelUnlock", winreg.HKEY_CURRENT_USER),
        "local_machine_app_model_unlock": (r"SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock", winreg.HKEY_LOCAL_MACHINE),
    }
    output: dict[str, Any] = {}
    for label, (path, root) in paths.items():
        entry: dict[str, Any] = {"key_present": False, "values": {}}
        try:
            with winreg.OpenKey(root, path, 0, winreg.KEY_READ) as key:
                entry["key_present"] = True
                for value_name in ("AllowDevelopmentWithoutDevLicense", "AllowAllTrustedApps"):
                    try:
                        value, _kind = winreg.QueryValueEx(key, value_name)
                        entry["values"][value_name] = int(value) if isinstance(value, int) else "VALUE_PRESENT_NON_INTEGER"
                    except FileNotFoundError:
                        entry["values"][value_name] = "VALUE_ABSENT"
        except FileNotFoundError:
            pass
        output[label] = entry
    enabled = any(entry["values"].get("AllowDevelopmentWithoutDevLicense") == 1 for entry in output.values())
    output["developer_mode_observed_enabled"] = enabled
    return output


def powershell_executable() -> str:
    return shutil.which("pwsh") or shutil.which("powershell") or "powershell"


def ps_json(script: str, timeout: int = 25) -> tuple[int, object | None]:
    try:
        completed = run([powershell_executable(), "-NoProfile", "-NonInteractive", "-Command", script], timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return 70, None
    if completed.returncode != 0:
        return completed.returncode, None
    text = completed.stdout.decode("utf-8", errors="replace").strip().lstrip("\ufeff")
    try:
        return 0, json.loads(text) if text else None
    except json.JSONDecodeError:
        return 71, None


def cim_audit() -> dict[str, Any]:
    output: dict[str, Any] = {}
    queries = {
        "operating_system": "Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber,OSArchitecture,ProductType | ConvertTo-Json -Compress",
        "computer_system": "Get-CimInstance Win32_ComputerSystem | Select-Object HypervisorPresent,Manufacturer,Model,TotalPhysicalMemory,NumberOfLogicalProcessors | ConvertTo-Json -Compress",
        "processor": "Get-CimInstance Win32_Processor | Select-Object -First 1 Name,NumberOfCores,NumberOfLogicalProcessors,VirtualizationFirmwareEnabled,VMMonitorModeExtensions,SecondLevelAddressTranslationExtensions | ConvertTo-Json -Compress",
        "optional_features": "Get-CimInstance Win32_OptionalFeature | Where-Object Name -in @('Microsoft-Hyper-V-All','Microsoft-Hyper-V-Hypervisor','Microsoft-Hyper-V-Management-PowerShell','HypervisorPlatform','VirtualMachinePlatform','Containers-DisposableClientVM') | Select-Object Name,InstallState | ConvertTo-Json -Compress",
    }
    for name, script in queries.items():
        rc, value = ps_json(script)
        output[name] = value if rc == 0 else {"query_rc": rc, "unavailable": True}
    return output


def service_command_volume_audit() -> dict[str, Any]:
    service_script = "$rows=@(); foreach($n in @('vmms','vmcompute','HvHost','VBoxSDrv','vhdsvc')){ $x=Get-Service -Name $n -ErrorAction SilentlyContinue; if($x){$rows += [pscustomobject]@{Name=$x.Name;Status=[string]$x.Status;StartType=[string]$x.StartType}} }; $rows | ConvertTo-Json -Compress"
    service_rc, service_value = ps_json(service_script)
    services = []
    if service_rc == 0 and service_value:
        services = service_value if isinstance(service_value, list) else [service_value]
    known_services = ["vmms", "vmcompute", "HvHost", "VBoxSDrv", "vhdsvc"]
    observed_names = {str(item.get("Name", "")).lower() for item in services}
    services = services + [{"Name": name, "Status": "NOT_FOUND", "StartType": "NOT_FOUND"} for name in known_services if name.lower() not in observed_names]
    command_names = ["Get-VM", "New-VM", "New-VHD", "Mount-VHD", "VBoxManage", "vmrun", "qemu-img", "qemu-system-x86_64", "dism", "diskpart", "fsutil", "vmconnect", "icacls", "New-LocalUser", "Add-LocalGroupMember", "secedit", "Subst"]
    command_script = "$rows=@(); foreach($n in @('Get-VM','New-VM','New-VHD','Mount-VHD','VBoxManage','vmrun','qemu-img','qemu-system-x86_64','dism','diskpart','fsutil','vmconnect','icacls','New-LocalUser','Add-LocalGroupMember','secedit','Subst')){ $x=Get-Command -Name $n -ErrorAction SilentlyContinue; if($x){$rows += [pscustomobject]@{Name=$x.Name;CommandType=[string]$x.CommandType}} }; $rows | ConvertTo-Json -Compress"
    command_rc, command_value = ps_json(command_script)
    observed_commands = command_value if isinstance(command_value, list) else ([command_value] if isinstance(command_value, dict) else [])
    by_command = {str(item.get("Name", "")).lower(): str(item.get("CommandType", "")) for item in observed_commands}
    commands = [{"name": name, "available": name.lower() in by_command or shutil.which(name) is not None, "kind": by_command.get(name.lower(), "EXECUTABLE" if shutil.which(name) else "ABSENT")} for name in command_names]
    volume_script = "Get-Volume | Where-Object DriveLetter -in @('C','D') | Sort-Object DriveLetter | Select-Object @{n='Drive';e={[string]$_.DriveLetter}},FileSystemType,DriveType,HealthStatus,@{n='SizeGB';e={[math]::Round($_.Size/1GB,2)}},@{n='FreeGB';e={[math]::Round($_.SizeRemaining/1GB,2)}} | ConvertTo-Json -Compress"
    volume_rc, volume_value = ps_json(volume_script)
    volumes = []
    if volume_rc == 0 and volume_value:
        volumes = volume_value if isinstance(volume_value, list) else [volume_value]
    audit: dict[str, Any] = {
        "services_query_rc": service_rc,
        "commands_query_rc": command_rc,
        "services": [{"name": item.get("Name"), "status": str(item.get("Status")), "start_type": str(item.get("StartType"))} for item in services],
        "tools": commands,
        "volumes_query_rc": volume_rc,
        "local_fixed_volumes_size_and_free_only": volumes,
    }
    fsutil = shutil.which("fsutil")
    if fsutil:
        try:
            quota = run([fsutil, "quota", "query", "C:"], timeout=15)
            audit["fsutil_quota_query"] = {
                "rc": quota.returncode,
                "result": "READONLY_QUERY_RETURNED_OUTPUT_SANITIZED" if quota.returncode == 0 else "NOT_ENABLED_OR_ACCESS_DENIED_RAW_OUTPUT_DISCARDED",
            }
        except (OSError, subprocess.TimeoutExpired):
            audit["fsutil_quota_query"] = {"rc": 70, "result": "QUERY_FAILED_OUTPUT_DISCARDED"}
    else:
        audit["fsutil_quota_query"] = {"rc": 127, "result": "FSUTIL_UNAVAILABLE"}
    return audit


def symlink_probe() -> dict[str, Any]:
    base = (REPO_ROOT / "artifacts").resolve()
    base.mkdir(parents=True, exist_ok=True)
    probe = Path(tempfile.mkdtemp(prefix="m7qa-symlink-audit-", dir=base))
    result: dict[str, Any] = {"probe_root_label": "QA_OWNED_IGNORED_TEMP"}
    cleaned = False
    try:
        target = probe / "target.bin"
        target.write_bytes(b"synthetic-symlink-audit-target")
        link = probe / "link.bin"
        try:
            os.symlink(target, link)
            stat_value = os.lstat(link)
            result.update({
                "created": True,
                "is_symlink": link.is_symlink(),
                "reparse_observed": bool(getattr(stat_value, "st_file_attributes", 0) & 0x0400),
                "winerror": None,
                "rc": 0,
                "result": "SYMLINK_CREATED_IN_QA_TEMP",
            })
            link.unlink()
        except OSError as exc:
            result.update({
                "created": False,
                "is_symlink": False,
                "reparse_observed": False,
                "winerror": exc.winerror,
                "errno": exc.errno,
                "exception_type": type(exc).__name__,
                "rc": 1,
                "result": "SYMLINK_CREATION_DENIED",
            })
    finally:
        cleaned = not probe.exists()
        shutil.rmtree(probe, ignore_errors=True)
        cleaned = not probe.exists()
    result["probe_cleaned"] = cleaned
    return result


def build_audit() -> dict[str, Any]:
    identity = whoami_audit()
    developer = registry_state()
    cim = cim_audit()
    env = service_command_volume_audit()
    symlink = symlink_probe()
    cs = cim.get("computer_system") if isinstance(cim.get("computer_system"), dict) else {}
    tools = {item["name"]: item["available"] for item in env["tools"]}
    services = {item["name"].lower(): item for item in env["services"]}
    hypervisor_ready = bool(cs.get("HypervisorPresent")) and services.get("vmms", {}).get("status") not in {"NOT_FOUND", "Stopped"} and tools.get("Get-VM")
    vm_tool_available = any(tools.get(name) for name in ("Get-VM", "VBoxManage", "vmrun", "qemu-system-x86_64"))
    symlink_ready = symlink.get("created") is True or identity.get("se_create_symbolic_link_privilege_present") or developer.get("developer_mode_observed_enabled")
    statuses = {
        "D-FS-004": {
            "test_id": "D-FS-004",
            "authorization_status": "AUTHORIZED_BY_ITEM183",
            "resource_status": "RESOURCE_READY" if symlink_ready else "AUTHORIZED_NOT_READY",
            "current_product_status": "BLOCKED",
            "observed_winerror": symlink.get("winerror"),
            "reason": "SYMLINK_CAPABILITY_AVAILABLE" if symlink_ready else "CURRENT_MEDIUM_ISOLATED_TOKEN_LACKS_SYMLINK_CAPABILITY",
            "product_pass": False,
        },
        "F-DUR-008": {
            "test_id": "F-DUR-008",
            "authorization_status": "AUTHORIZED_BY_ITEM183",
            "resource_status": "RESOURCE_READY" if hypervisor_ready or vm_tool_available else "AUTHORIZED_NOT_READY",
            "current_product_status": "BLOCKED",
            "reason": "ISOLATED_VM_RESOURCE_MUST_BE_EXPLICITLY_CONFIGURED" if hypervisor_ready or vm_tool_available else "NO_USABLE_HYPERVISOR_VM_TOOL_OR_DISPOSABLE_FAULT_VOLUME",
            "product_pass": False,
        },
        "F-DUR-011": {
            "test_id": "F-DUR-011",
            "authorization_status": "AUTHORIZED_BY_ITEM183",
            "resource_status": "RESOURCE_READY" if hypervisor_ready or vm_tool_available else "AUTHORIZED_NOT_READY",
            "current_product_status": "BLOCKED",
            "reason": "ISOLATED_VM_AND_REORDER_CONTROLLER_MUST_BE_EXPLICITLY_CONFIGURED" if hypervisor_ready or vm_tool_available else "NO_ISOLATED_VM_POWER_CUT_AND_STORAGE_REORDER_CONTROLLER",
            "product_pass": False,
        },
    }
    output = {
        "schema_version": "1.0",
        "kind": "m7_v21_resource_readiness_audit",
        "audited_at_utc": utc_now(),
        "authorization": {"item": 183, "scope": "ONE_TIME_ISOLATED_QA_RESOURCES", "resource_authorization_is_not_product_pass": True},
        "scope": "Read-only host/OS/token/registry/CIM/service/tool queries plus one cleaned symlink attempt in a QA-owned ignored temporary root.",
        "global_changes_made": False,
        "accounts_created": 0,
        "volumes_or_vms_created_or_mounted": 0,
        "host_identity": {
            "platform": platform.system(),
            "os_release": platform.release(),
            "os_version": platform.version(),
            "python_version": sys.version.split()[0],
            "host_name_redacted": "QA_HOST",
            "process_identity": identity,
        },
        "developer_mode_registry": developer,
        "cim": cim,
        "services_tools_volumes": env,
        "symlink_probe": symlink,
        "capability_conclusions": {
            "hypervisor_present": bool(cs.get("HypervisorPresent")),
            "hyperv_management_available": bool(hypervisor_ready),
            "other_vm_tool_available": bool(vm_tool_available),
            "isolated_vm_ready_now": False,
            "disposable_fault_vhdx_ready_now": False,
            "real_enospc_controller_ready_now": False,
            "real_power_cut_controller_ready_now": False,
            "storage_reorder_controller_ready_now": False,
            "symlink_ready_now": bool(symlink_ready),
        },
        "resources": statuses,
        "owner_operator_next": [
            "Provide an isolated QA identity or explicitly enable the Owner-selected symlink capability for that isolated identity only; do not grant the QA worker elevated Administrator privileges.",
            "Provide an isolated VM (Hyper-V enabled host or external Owner-supplied VM) with a guest OS/Python and exact candidate archive access, separated from any production disk/network/state.",
            "Attach a uniquely marked disposable fault VHDX for real ENOSPC fill and hard power-cut/reboot; provide an approved storage delay/reorder controller for deterministic reorder evidence.",
            "Return only non-secret environment identifiers, snapshot/volume nonces, controller attestations and evidence-root location; never return passwords/tokens."
        ],
        "product_runtime_pass": False,
    }
    serialized = json.dumps(output, ensure_ascii=False)
    forbidden_markers = ("S-1-5-21-257475297", "C:\\\\Users\\\\", "AppData\\\\Local\\\\Temp", "password=", "Bearer ")
    if any(marker in serialized for marker in forbidden_markers):
        raise RuntimeError("AUDIT_SANITIZATION_FAILED")
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    report = build_audit()
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"output": str(target), "resources": {k: v["resource_status"] for k, v in report["resources"].items()}, "symlink_winerror": report["symlink_probe"].get("winerror"), "cleaned": report["symlink_probe"].get("probe_cleaned")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
