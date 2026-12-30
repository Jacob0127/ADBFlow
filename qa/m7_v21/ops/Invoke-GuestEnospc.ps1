[CmdletBinding(SupportsShouldProcess=$true)]
param(
 [Parameter(Mandatory)][ValidatePattern('^[D-Z]$')][string]$FaultDriveLetter,
 [Parameter(Mandatory)][ValidatePattern('^volqa-[0-9a-f]{8,32}$')][string]$VolumeNonce,
 [Parameter(Mandatory)][string]$EvidencePath,
 [switch]$Execute,[switch]$ConfirmDisposableQaVolumeOnly
)
$ErrorActionPreference='Stop'
$root=($FaultDriveLetter+':\');$marker=Join-Path $root ('M7QA-DISPOSABLE-VOLUME-'+$VolumeNonce+'.json')
if(-not $Execute){[ordered]@{scope='OWNER_OPERATOR_EXPLICIT_ONLY';drive_label=$FaultDriveLetter;volume_nonce=$VolumeNonce;marker_required=$true;actual_write_performed=$false;product_runtime_pass=$false}|ConvertTo-Json;exit 0}
if(-not $ConfirmDisposableQaVolumeOnly){throw 'Explicit disposable marked-volume confirmation required.'}
if(-not(Test-Path -LiteralPath $marker -PathType Leaf)){throw 'Volume evidence marker missing.'}
$mark=Get-Content -LiteralPath $marker -Raw|ConvertFrom-Json
if($mark.volume_nonce -ne $VolumeNonce -or $mark.disposable -ne $true -or $mark.item -ne 183){throw 'Marker does not prove a disposable Item183 volume.'}
$filler=Join-Path $root ('M7QA-ENOSPC-FILLER-'+$VolumeNonce+'.bin')
if(Test-Path -LiteralPath $filler){throw 'Filler exists; use a fresh one-time snapshot.'}
$before=(Get-PSDrive -Name $FaultDriveLetter).Free;$written=[long]0;$errorCode=$null;$errorType=$null
$buffer=New-Object byte[] (1MB);[Array]::Fill($buffer,[byte]0x5A);$stream=$null
try{
 if($PSCmdlet.ShouldProcess($FaultDriveLetter,'Fill only the marked disposable QA volume until real ENOSPC')){
  $stream=[IO.File]::Open($filler,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
  while($true){$stream.Write($buffer,0,$buffer.Length);$stream.Flush($true);$written+=$buffer.Length}
 }
}catch [IO.IOException]{$errorType=$_.Exception.GetType().FullName;$errorCode=$_.Exception.HResult -band 0xFFFF}finally{if($stream){$stream.Dispose()}}
if($errorCode -notin @(28,112)){throw ('Fault did not end in ENOSPC/ERROR_DISK_FULL; code='+$errorCode)}
$after=(Get-PSDrive -Name $FaultDriveLetter).Free
$result=[ordered]@{scope='RESOURCE_FAULT_ATTESTATION_NOT_PRODUCT_PASS';item=183;volume_nonce=$VolumeNonce;drive_label=$FaultDriveLetter;controller='REAL_FILL_MARKED_DISPOSABLE_VHDX';ordinary_directory_mock_used=$false;process_kill_substitute_used=$false;real_fs_error=$(if($errorCode -eq 112){'ERROR_DISK_FULL'}else{'ENOSPC'});os_error_number=$errorCode;exception_type=$errorType;filler_bytes_written=$written;free_bytes_before=$before;free_bytes_after=$after;write_failed=$true;completed_at=[DateTime]::UtcNow.ToString('o');cleanup_performed=$false;product_runtime_pass=$false}
$result|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $EvidencePath -Encoding utf8;$result|ConvertTo-Json -Depth 8
