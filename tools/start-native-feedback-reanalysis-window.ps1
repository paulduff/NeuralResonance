param([Parameter(Mandatory=$true)][string]$PackageDirectory,[switch]$InWindow,[string]$LaunchTaskName='')
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '_start-dnne-project.ps1')
$package=(Resolve-Path -LiteralPath $PackageDirectory).Path
$configuration=Get-Content -LiteralPath (Join-Path $package 'configuration.json') -Raw | ConvertFrom-Json
$signalStudy=($configuration.PSObject.Properties.Name -contains 'SavedSignalStudy') -and [bool]$configuration.SavedSignalStudy
if(-not $configuration.NoLiveMonitoring -or -not $configuration.SavedActiveFeedbackReanalysis -or
   $configuration.ExpectedControls -ne 10 -or $configuration.ExpectedSourceSteps -ne 393216 -or $configuration.NativeCaptureRerun){throw 'Unexpected saved feedback study.'}
function Sha([string]$Path){(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash}
function Assert-Package {
 foreach($entry in $configuration.PackageFiles){if((Sha (Join-Path $package $entry.Path)) -ne $entry.Sha256){throw ('Frozen input changed: '+$entry.Path)}}
 if((Sha $configuration.PythonExecutable) -ne $configuration.PythonExecutableSha256){throw 'Python executable changed.'}
}
if(-not $InWindow){
 Assert-Package
 if(Test-Path -LiteralPath (Join-Path $package 'launch.json')){throw 'This package already has a launch record; preserve it.'}
 & (Join-Path $package 'backup-run.ps1') -Source $package -Destination $configuration.BackupDestination
 if(-not $?){throw 'Initial backup failed.'}
 $prefix=if($signalStudy){'DNNE-Feedback-Signal-'}else{'DNNE-Feedback-Reanalysis-'}
 $taskName=$prefix+[Guid]::NewGuid().ToString('N').Substring(0,12)
 $shell=Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
 $arguments=@('-NoLogo','-NoProfile','-NoExit','-ExecutionPolicy','Bypass','-File',$PSCommandPath,'-InWindow','-LaunchTaskName',$taskName,'-PackageDirectory',$package)
 $action=New-ScheduledTaskAction -Execute $shell -Argument (($arguments | ForEach-Object {ConvertTo-ProcessArgument $_}) -join ' ') -WorkingDirectory $package
 $principal=New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
 $settings=New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
 Register-ScheduledTask -TaskName $taskName -Action $action -Principal $principal -Settings $settings | Out-Null
 [ordered]@{TaskName=$taskName;RequestedUtc=[DateTime]::UtcNow.ToString('o');Package=$package;NoLiveMonitoring=$true} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $package 'launch.json') -Encoding UTF8
 Start-ScheduledTask -TaskName $taskName
 Write-Host ('Started independent visible PowerShell task: '+$taskName)
 Write-Host ('Results: '+$package)
 return
}
function Stage([string]$Name,[string]$LogName){
 Write-Host ('Stage: '+$Name)
 $writer=[IO.StreamWriter]::new((Join-Path $package $LogName),$false,[Text.UTF8Encoding]::new($false));$writer.AutoFlush=$true
 $previous=$ErrorActionPreference
 try{
  $ErrorActionPreference='Continue'
  & $configuration.PythonExecutable -I -B (Join-Path $package 'source/tools/native_feedback_reanalysis.py') $Name $package 2>&1 | ForEach-Object {
   $line=if($_ -is [System.Management.Automation.ErrorRecord]){[string]$_.Exception.Message}else{[string]$_}
   $writer.WriteLine($line);Write-Host $line
  } -ErrorAction Stop
  $nativeExit=$LASTEXITCODE
 }finally{$writer.Dispose();$ErrorActionPreference=$previous}
 if($nativeExit -ne 0){throw ($LogName+' exited '+$nativeExit)}
}
$status=[ordered]@{Status='RUNNING';ExitCode=$null;Revision=$configuration.Revision;NoLiveMonitoring=$true;
 SavedCaptureReanalysis=$true;SavedSignalStudy=$signalStudy;SignalReviewPassed=$false;PlanControlsPassed=$false;OriginalFeedbackAccountingPassed=$false;
 NativeCaptureRerun=$false;NativeBodyExecuted=$false;SensoryModelExecuted=$false;
 LiveBrainAccessed=$false;OldSavesLoaded=$false;OriginalNumericalLimitsChanged=$false;
 PhysiologicalFiringQualified=$false;NeuronalMotorAuthority=$false;AvatarStandingQualified=$false;
 IndependentCoupledAccuracyQualified=$false}
$statusPath=Join-Path $package 'window-status.json';$transcribing=$false
if(Test-Path -LiteralPath $statusPath){throw 'Refusing to overwrite an earlier run.'}
function Save-Status([string]$Stage){$status['Stage']=$Stage;$status | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $statusPath -Encoding UTF8}
try{
 Start-Transcript -Path (Join-Path $package 'powershell.log') | Out-Null;$transcribing=$true
 Write-Host ('Results: '+$package)
 if($signalStudy){
  $Host.UI.RawUI.WindowTitle='DNNE saved sensory voltages - '+(Split-Path $package -Leaf)
  Write-Host 'Tracing 393,216 original samples from canal displacement to nerve voltage and the recorded firing threshold.'
  Write-Host 'The two inventory checks can each take several minutes. Progress is printed during frame decoding.'
 }
 Write-Host 'Rechecking saved feedback only. Both original 11.45 GB copies are verified before and after analysis. No Unity, neuron or muscle will run.'
 Assert-Package;Save-Status 'preflight';Stage 'preflight' 'preflight.log'
 Save-Status 'original-preservation';Stage 'verify-before' 'original-before.log'
 Save-Status 'reader-controls';Stage 'controls' 'plan-controls.log';$status.PlanControlsPassed=$true
 if($signalStudy){
  Save-Status 'saved-signal-analysis';Stage 'analyse' 'saved-signal.log';$status.SignalReviewPassed=$true
 }else{
  Save-Status 'saved-feedback-analysis';Stage 'analyse' 'native-analysis.log';$status.OriginalFeedbackAccountingPassed=$true
 }
 $status.Status='DIAGNOSTICS_COMPLETE';$status.ExitCode=0
}catch{$status.Status='FAILED';$status.ExitCode=1;$status['Error']=$_.Exception.ToString();Write-Host ('FAILED: '+$_.Exception.Message) -ForegroundColor Red}
finally{
 if($null -eq $status.ExitCode){$status.Status='INTERRUPTED';$status.ExitCode=2}
 Save-Status 'preservation'
 try{
  Stage 'preflight' 'postflight.log';Assert-Package
  if(-not (Test-Path -LiteralPath (Join-Path $package 'original-preservation-before.json'))){throw 'Original complete preverification did not finish.'}
  Stage 'verify-after' 'original-after.log';$status['OriginalCapturesAndDependenciesPreserved']=$true
 }catch{$status.Status='FAILED';$status.ExitCode=1;$status.OriginalFeedbackAccountingPassed=$false;$status.SignalReviewPassed=$false;$status['PreservationError']=$_.Exception.ToString();Write-Host ('PRESERVATION FAILED: '+$_.Exception.Message) -ForegroundColor Red}
 $status['CompletedUtc']=[DateTime]::UtcNow.ToString('o')
 if($transcribing){Stop-Transcript | Out-Null}
 Save-Status 'complete-before-backup'
 try{& (Join-Path $package 'backup-run.ps1') -Source $package -Destination $configuration.BackupDestination;if(-not $?){throw 'Backup failed.'}}
 catch{$status.Status='FAILED';$status.ExitCode=1;$status['BackupError']=$_.Exception.ToString();Save-Status 'backup-failed';Write-Host ('BACKUP FAILED: '+$_.Exception.Message) -ForegroundColor Red}
 if($LaunchTaskName){Unregister-ScheduledTask -TaskName $LaunchTaskName -Confirm:$false -ErrorAction SilentlyContinue}
 Write-Host ('========== '+$status.Status+' ==========') -ForegroundColor Cyan
 Write-Host ('Results: '+$package)
 if($signalStudy){
  Write-Host 'Tell Orion the saved sensory voltage result. This measures recorded samples only. Firing physiology and standing remain unqualified.'
 }else{Write-Host 'Tell Orion the saved active-feedback outcome. Original event/force accounting, coupled accuracy, physiological control and Avatar standing are separate.'}
}
