[CmdletBinding(SupportsShouldProcess=$true)]
param(
 [Parameter(Mandatory)][ValidatePattern('^m7qa-vm-[0-9a-f]{8,32}$')][string]$VmId,
 [Parameter(Mandatory)][ValidatePattern('^vmqa-[0-9a-f]{8,32}$')][string]$EnvironmentId,
 [Parameter(Mandatory)][ValidatePattern('^volqa-[0-9a-f]{8,32}$')][string]$VolumeNonce,
 [Parameter(Mandatory)][string]$VmRoot,
 [Parameter(Mandatory)][string]$SourceQaVhdx,
 [Parameter(Mandatory)][string]$FaultVhdxPath,
 [Parameter(Mandatory)][string]$EvidenceRoot,
 [ValidateSet(64,128,256,512)][int]$FaultVhdxSizeMB=256,
 [switch]$Execute,[switch]$ConfirmOneTimeIsolatedQa,[switch]$GuestSetupCompleted
)
$ErrorActionPreference='Stop'
$plan=[ordered]@{script='Prepare-IsolatedQAVm.ps1';scope='OWNER_OPERATOR_EXPLICIT_ONLY';item=183;environment_id=$EnvironmentId;vm_id=$VmId;volume_nonce=$VolumeNonce;requires_hyperv=$true;requires_elevation=$true;requires_offline_qa_guest_vhdx=$true;requires_guest_volume_mark=$true;creates_only_with_Execute_and_confirm=$true;creates_reorder_controller=$false;stores_or_requests_credentials=$false}
if(-not $Execute){$plan|ConvertTo-Json -Depth 6;exit 0}
if(-not $ConfirmOneTimeIsolatedQa){throw 'Explicit one-time Item183 confirmation required.'}
$principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'Owner/ops elevated token required for Hyper-V creation.'}
Import-Module Hyper-V -ErrorAction Stop
if(-not(Get-Command New-VM,New-VHD,Checkpoint-VM -ErrorAction SilentlyContinue)){throw 'Hyper-V management cmdlets unavailable.'}
if(-not(Test-Path -LiteralPath $SourceQaVhdx -PathType Leaf)){throw 'Owner-supplied offline QA guest VHDX missing.'}
if(Test-Path -LiteralPath $FaultVhdxPath){throw 'Disposable fault VHDX path already exists.'}
if(Get-VM -Name $VmId -ErrorAction SilentlyContinue){throw 'QA VM identifier already exists.'}
New-Item -ItemType Directory -Force -Path $VmRoot,$EvidenceRoot|Out-Null
$vmFolder=Join-Path $VmRoot $VmId
if(Test-Path -LiteralPath $vmFolder){throw 'QA VM folder already exists.'}
New-Item -ItemType Directory -Path $vmFolder|Out-Null
$guestVhdx=Join-Path $vmFolder ($VmId+'.vhdx')
Copy-Item -LiteralPath $SourceQaVhdx -Destination $guestVhdx
if($PSCmdlet.ShouldProcess($VmId,'Create isolated Hyper-V QA VM with disposable fault VHDX')){
 New-VM -Name $VmId -Path $vmFolder -VHDPath $guestVhdx -Generation 2 -MemoryStartupBytes 4GB|Out-Null
 Set-VM -Name $VmId -AutomaticCheckpointsEnabled $false -CheckpointType Standard
 Get-VMNetworkAdapter -VMName $VmId -ErrorAction SilentlyContinue|Remove-VMNetworkAdapter -Confirm:$false
 New-VHD -Path $FaultVhdxPath -Dynamic -SizeBytes ($FaultVhdxSizeMB*1MB)|Out-Null
 Add-VMHardDiskDrive -VMName $VmId -Path $FaultVhdxPath
 $base='QA-CLEAN-'+$VolumeNonce;$fault='QA-PRE-FAULT-'+$VolumeNonce
 if($GuestSetupCompleted){
  if((Get-VM -Name $VmId).State -ne 'Off'){throw 'Guest must be shut down after interactive offline setup.'}
  Checkpoint-VM -Name $VmId -SnapshotName $base|Out-Null
  Checkpoint-VM -Name $VmId -SnapshotName $fault|Out-Null
 }else{$base='PENDING_OPERATOR_GUEST_SETUP_AND_SNAPSHOT';$fault=$base}
 $result=[ordered]@{scope='RESOURCE_PREPARATION_NOT_PRODUCT_PASS';status=$(if($GuestSetupCompleted){'VM_AND_FAULT_VOLUME_PREPARED_REQUIRES_CONTROLLER_ATTESTATIONS'}else{'VM_CREATED_WAIT_FOR_INTERACTIVE_GUEST_SETUP'});item=183;environment_id=$EnvironmentId;vm_id=$VmId;volume_nonce=$VolumeNonce;volume_role='SEPARATE_DISPOSABLE_MARKED_FAULT_VHDX_ONLY';fault_vhdx_label='QA_DISPOSABLE_FAULT_VHDX';base_snapshot_name=$base;fault_snapshot_name=$fault;network='NO_VM_NETWORK_ADAPTER_ATTACHED';reorder_controller='NOT_PROVIDED_BY_THIS_SCRIPT';product_runtime_pass=$false}
 $outFile=Join-Path $EvidenceRoot ('vm-prep-'+$VolumeNonce+'.json');$result|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $outFile -Encoding utf8;$result|ConvertTo-Json -Depth 8
}
