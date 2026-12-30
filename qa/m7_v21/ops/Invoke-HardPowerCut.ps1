[CmdletBinding(SupportsShouldProcess=$true)]
param(
 [Parameter(Mandatory)][ValidatePattern('^m7qa-vm-[0-9a-f]{8,32}$')][string]$VmId,
 [Parameter(Mandatory)][ValidatePattern('^vmqa-[0-9a-f]{8,32}$')][string]$EnvironmentId,
 [Parameter(Mandatory)][ValidatePattern('^snapqa-[0-9a-f]{8,32}$')][string]$SnapshotId,
 [Parameter(Mandatory)][string]$EvidencePath,
 [ValidateSet('HYPERV_STOP_VM_TURN_OFF','OWNER_APPROVED_HARD_POWER_CUTTER')][string]$PowerController='HYPERV_STOP_VM_TURN_OFF',
 [string]$ReorderControllerAttestation='',
 [switch]$Execute,[switch]$ConfirmRealPowerCutOnly
)
$ErrorActionPreference='Stop'
if(-not $Execute){
 [ordered]@{script='Invoke-HardPowerCut.ps1';scope='OWNER_OPERATOR_EXPLICIT_ONLY';item=183;vm_id=$VmId;environment_id=$EnvironmentId;snapshot_id=$SnapshotId;must_use_Stop_VM_TurnOff=$true;process_kill_substitute_allowed=$false;reorder_controller_required_separately=$true;product_runtime_pass=$false}|ConvertTo-Json -Depth 6
 exit 0
}
if(-not $ConfirmRealPowerCutOnly){throw 'Explicit real power-cut confirmation required.'}
if($PowerController -ne 'HYPERV_STOP_VM_TURN_OFF'){throw 'Hyper-V script supports only Stop-VM -TurnOff; an approved external cutter must produce its own attestation.'}
$principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Owner/ops elevated token required.'}
Import-Module Hyper-V -ErrorAction Stop
$vm=Get-VM -Name $VmId -ErrorAction Stop
if($vm.State -ne 'Running'){throw 'VM must be running before the planned power cut.'}
if($PSCmdlet.ShouldProcess($VmId,'Stop-VM -TurnOff hard power cut then reboot same QA VM and volume')){
 $cutAt=[DateTime]::UtcNow.ToString('o')
 Stop-VM -Name $VmId -TurnOff -Force
 $off=Get-VM -Name $VmId
 $offObserved=($off.State -eq 'Off')
 Start-VM -Name $VmId
 $deadline=[DateTime]::UtcNow.AddMinutes(3)
 do{Start-Sleep -Seconds 1;$on=Get-VM -Name $VmId}while($on.State -ne 'Running' -and [DateTime]::UtcNow -lt $deadline)
 $heartbeat=$null
 if($on.State -eq 'Running'){
  $integ=Get-VMIntegrationService -VMName $VmId -Name Heartbeat -ErrorAction SilentlyContinue
  if($integ){$heartbeat=[string]$integ.PrimaryStatusDescription}
 }
 $result=[ordered]@{scope='RESOURCE_FAULT_ATTESTATION_NOT_PRODUCT_PASS';item=183;environment_id=$EnvironmentId;vm_id=$VmId;snapshot_id=$SnapshotId;power_controller=$PowerController;hard_power_cut_at_utc=$cutAt;forced_power_off_observed=$offObserved;state_after_cut=[string]$off.State;state_after_restart=[string]$on.State;heartbeat_status=$heartbeat;ordinary_process_kill_used=$false;restart_from_same_snapshot_and_volume_requires_guest_boot_attestation=$true;reorder_controller_attestation_label=$(if($ReorderControllerAttestation){'OWNER_PROVIDED_SEPARATE_DOCUMENT_REF'}else{'ABSENT'});reorder_injection_performed_by_this_script=$false;product_runtime_pass=$false}
 $result|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $EvidencePath -Encoding utf8;$result|ConvertTo-Json -Depth 8
}
