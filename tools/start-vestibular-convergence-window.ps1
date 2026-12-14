param([Parameter(Mandatory=$true)][string]$PackageDirectory,[switch]$InWindow,[string]$LaunchTaskName='')
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '_start-dnne-project.ps1')
$package=(Resolve-Path -LiteralPath $PackageDirectory).Path
$configuration=Get-Content -LiteralPath (Join-Path $package 'configuration.json') -Raw | ConvertFrom-Json
$feedback=($configuration.PSObject.Properties.Name -contains 'VestibularFeedbackStudy') -and [bool]$configuration.VestibularFeedbackStudy
$active=($configuration.PSObject.Properties.Name -contains 'ActiveVestibularStudy') -and [bool]$configuration.ActiveVestibularStudy
$footLoad=($configuration.PSObject.Properties.Name -contains 'FootLoadStudy') -and [bool]$configuration.FootLoadStudy
$plantar=($configuration.PSObject.Properties.Name -contains 'PlantarObservationStudy') -and [bool]$configuration.PlantarObservationStudy
$loadReplay=($configuration.PSObject.Properties.Name -contains 'VestibularLoadStudy') -and [bool]$configuration.VestibularLoadStudy
$merkel=($configuration.PSObject.Properties.Name -contains 'MerkelFibreStudy') -and [bool]$configuration.MerkelFibreStudy
$plantarIngress=($configuration.PSObject.Properties.Name -contains 'PlantarIngressStudy') -and [bool]$configuration.PlantarIngressStudy
$currentStudy=($configuration.PSObject.Properties.Name -contains 'AfferentCurrentStudy') -and [bool]$configuration.AfferentCurrentStudy
$transferStudy=($configuration.PSObject.Properties.Name -contains 'VestibularTransferStudy') -and [bool]$configuration.VestibularTransferStudy
$tissue=($configuration.PSObject.Properties.Name -contains 'PlantarTransferStudy') -and [bool]$configuration.PlantarTransferStudy
$sharedSpinal=($configuration.PSObject.Properties.Name -contains 'SharedSpinalStudy') -and [bool]$configuration.SharedSpinalStudy
$footPeer=($configuration.PSObject.Properties.Name -contains 'PlantarPeerStudy') -and [bool]$configuration.PlantarPeerStudy
$costControls=($configuration.PSObject.Properties.Name -contains 'FeedbackCostControls') -and [bool]$configuration.FeedbackCostControls
if($costControls -and (-not $footPeer -or $configuration.PythonCostControls -ne 8)){throw 'Unexpected timing controls.'}
if($footPeer -and (-not $sharedSpinal -or $configuration.ExpectedPeerIntervals -ne 22)){throw 'Unexpected plantar peer protocol.'}
if($sharedSpinal -and ($tissue -or $transferStudy -or $currentStudy -or $plantarIngress -or $merkel -or $plantar -or $loadReplay -or $active -or $feedback -or $footLoad -or $configuration.Histories.Count -ne 5)){throw 'Unexpected shared spinal study.'}
if($tissue -and ($transferStudy -or $currentStudy -or $plantarIngress -or $merkel -or $plantar -or $loadReplay -or $active -or $feedback -or $footLoad -or $configuration.ExpectedHistories -ne 15 -or $configuration.ExpectedEndpoints -ne 203)){throw 'Unexpected plantar transfer study.'}
if($transferStudy -and ($currentStudy -or $plantarIngress -or $merkel -or $plantar -or $loadReplay -or $active -or $feedback -or $footLoad -or $configuration.ExpectedCases -ne 4 -or $configuration.ExpectedSensorySteps -ne 540672)){throw 'Unexpected vestibular transfer study.'}
if($currentStudy -and ($plantarIngress -or $merkel -or $plantar -or $loadReplay -or $active -or $feedback -or $footLoad -or $configuration.ExpectedCases -ne 16)){throw 'Unexpected afferent current study.'}
if($plantarIngress -and ($merkel -or $plantar -or $loadReplay -or $active -or $feedback -or $footLoad -or $configuration.ExpectedOriginalSpikes -ne 64)){throw 'Unexpected plantar ingress study.'}
if($merkel -and ($plantar -or $loadReplay -or $active -or $feedback -or $footLoad -or $configuration.ExpectedStressHistories -ne 7)){throw 'Unexpected Merkel study.'}
if($plantar -and ($loadReplay -or $active -or $feedback -or $footLoad -or $configuration.ExpectedEndpoints -ne 223)){throw 'Unexpected plantar protocol.'}
if($loadReplay -and ($footLoad -or -not $active -or -not $feedback -or $configuration.ExpectedSensorySteps -ne 1851392)){throw 'Unexpected impact replay protocol.'}
$studyScript=if($sharedSpinal){'source/tools/shared_spinal_study.py'}elseif($tissue){'source/tools/plantar_transfer_study.py'}elseif($transferStudy){'source/tools/vestibular_transfer_study.py'}elseif($currentStudy){'source/tools/afferent_current_study.py'}elseif($plantarIngress){'source/tools/plantar_ingress_study.py'}elseif($merkel){'source/tools/merkel_fibre_study.py'}elseif($plantar){'source/tools/plantar_observation_study.py'}elseif($loadReplay){'source/tools/vestibular_load_replay.py'}elseif($footLoad){'source/tools/native_foot_load_study.py'}else{'source/tools/vestibular_convergence_study.py'}
$total=if($costControls){396}elseif($footPeer){389}elseif($sharedSpinal){373}elseif($tissue){364}elseif($transferStudy){139}elseif($currentStudy){134}elseif($plantarIngress){332}elseif($merkel){252}elseif($plantar){234}elseif($loadReplay){319}elseif($footLoad){317}elseif($active){293}elseif($feedback){275}else{261}
if($footLoad -and (-not $active -or -not $feedback -or $configuration.ExpectedPhysicalSteps -ne 200 -or -not $configuration.ZeroTension)){throw 'Unexpected passive foot-load study.'}
if((-not $sharedSpinal -and -not $tissue -and -not $transferStudy -and -not $currentStudy -and -not $plantarIngress -and -not $merkel -and -not $plantar -and -not $loadReplay -and -not $footLoad -and -not $configuration.VestibularConvergenceStudy) -or -not $configuration.NoLiveMonitoring -or $configuration.ExpectedTestCases -ne $total){throw 'Unexpected mixed vestibular protocol.'}
function Sha([string]$Path){(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash}
function Assert-Package {
 foreach($entry in $configuration.PackageFiles){if((Sha (Join-Path $package $entry.Path)) -ne $entry.Sha256){throw ('Frozen input changed: '+$entry.Path)}}
 foreach($name in @('Python','Dotnet')){if((Sha $configuration.($name+'Executable')) -ne $configuration.($name+'ExecutableSha256')){throw ($name+' executable changed.')}}
}
if(-not $InWindow){
 if(Test-Path -LiteralPath (Join-Path $package 'launch.json')){throw 'Already launched; use a fresh package.'}
 $manifest=Get-Content -LiteralPath (Join-Path $package 'backup-manifest.json') -Raw | ConvertFrom-Json
 if($manifest.Destination -ne $configuration.BackupDestination -or (Sha (Join-Path $package 'backup-manifest.json')) -ne (Sha (Join-Path $configuration.BackupDestination 'backup-manifest.json'))){throw 'Initial backup identities differ.'}
 foreach($entry in $manifest.Files){foreach($directory in @($package,$configuration.BackupDestination)){
  if((Sha (Join-Path $directory $entry.Path)) -ne $entry.Sha256){throw ('Initial source/backup differs: '+$entry.Path)}
 }}
 Assert-Package
 $taskName='DNNE-Vestibular-Convergence-'+[Guid]::NewGuid().ToString('N').Substring(0,12)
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
function Invoke-Logged([string]$Executable,[string[]]$NativeArguments,[string]$LogName){
 $writer=[IO.StreamWriter]::new((Join-Path $package $LogName),$false,[Text.UTF8Encoding]::new($false));$writer.AutoFlush=$true
 $previous=$ErrorActionPreference
 try{
  $ErrorActionPreference='Continue'
  & $Executable @NativeArguments 2>&1 | ForEach-Object {$line=if($_ -is [System.Management.Automation.ErrorRecord]){[string]$_.Exception.Message}else{[string]$_};$writer.WriteLine($line);Write-Host $line} -ErrorAction Stop
  $nativeExit=$LASTEXITCODE
 }finally{$writer.Dispose();$ErrorActionPreference=$previous}
 if($nativeExit -ne 0){throw ($LogName+' exited '+$nativeExit)}
}
function Stage([string]$Name){Invoke-Logged $configuration.PythonExecutable @('-I','-B',(Join-Path $package $studyScript),$Name,$package) ($Name+'.log')}
function Capture-Binaries([string]$Assembly,[string]$Name){
 $entries=@(Get-ChildItem -LiteralPath (Split-Path $Assembly -Parent) -File -Recurse | Sort-Object FullName | ForEach-Object {[ordered]@{Path=$_.FullName;Sha256=Sha $_.FullName}})
 ConvertTo-Json -InputObject $entries -Depth 5 | Set-Content -LiteralPath (Join-Path $package $Name) -Encoding UTF8
 return $entries
}
$status=[ordered]@{Status='RUNNING';ExitCode=$null;Revision=$configuration.Revision;NoLiveMonitoring=$true;TestExecutionAttempted=$false;ComponentChecksPassed=$false;NativeUnityExecuted=$false;LiveBrainAccessed=$false;OldSavesLoaded=$false;IndependentCoupledAccuracyQualified=$false;PhysiologicalFiringQualified=$false;StandingQualified=$false}
$statusPath=Join-Path $package 'window-status.json';$transcribing=$false;$testBinaries=@();$probeBinaries=@();$probe=$null
if(Test-Path -LiteralPath $statusPath){throw 'Refusing to overwrite an earlier run.'}
function Save-Status([string]$Name){$status['Stage']=$Name;$status | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $statusPath -Encoding UTF8}
try{
 Start-Transcript -Path (Join-Path $package 'powershell.log') | Out-Null;$transcribing=$true
 $Host.UI.RawUI.WindowTitle=if($sharedSpinal){'DNNE | heel and brainstem inputs to spinal neurons'}elseif($tissue){'Avatar | original foot contacts to spinal cells'}elseif($transferStudy){'Avatar | hair cell to vestibular nerve'}elseif($currentStudy){'Avatar | isolated vestibular nerve excitability'}elseif($plantarIngress){'DNNE touch nerves to spinal contacts'}elseif($merkel){'Avatar touch nerve - internal stress controls'}elseif($plantar){'DNNE saved foot load and impulse'}elseif($loadReplay){'DNNE saved contact to active balance nerves'}elseif($footLoad){'DNNE passive foot load and head motion'}elseif($active){'DNNE active vestibular cells - 293 controls'}elseif($feedback){'DNNE mixed vestibular feedback - 275 controls'}else{'DNNE mixed vestibular sources - 261 controls'}
 Write-Host ('Results: '+$package) -ForegroundColor Cyan
 if($costControls){
  $Host.UI.RawUI.WindowTitle='Avatar | feedback cost controls'
  Write-Host '396 managed cases and eight cost accounting checks. No Unity launch or performance result.'
 }elseif($footPeer){
  $Host.UI.RawUI.WindowTitle='Avatar | measured foot sequence and spinal timing on the protocol peer'
  Write-Host '389 controls, including 22 prescribed body intervals with eight original touch fibres. No Unity or standing assessment.'
 }elseif($sharedSpinal){
  Write-Host '373 controls, including five paired spinal histories. Prescribed heel and nucleus inputs. No live brain, muscle commands or standing.'
 }elseif($tissue){
  Write-Host '364 controls, 203 saved Unity endpoints and 15 tissue-to-spinal histories. No live body, brain or commands.'
 }elseif($transferStudy){
  Write-Host '139 controls, then 540,672 original sensory steps through four identified cells. No electrode, live world, motor command or release model.'
 }elseif($currentStudy){
  Write-Host '134 controls and 16 isolated nerve histories. Test current at the heminode. Remote voltage at node 2. No live brain, body or motor output.'
 }elseif($plantarIngress){
  Write-Host '332 checks, then replay seven prescribed stress histories through isolated spinal contacts twice. No live world, muscle commands or standing.'
 }elseif($merkel){
  Write-Host '252 controls and seven prescribed stress histories at two resolutions, with two independent ODE methods. No live body or brain.'
 }elseif($plantar){
  Write-Host '234 checks, then 223 archived endpoints through the body and contact inputs in two packet sizes. No Unity or live brain.'
 }elseif($loadReplay){
  Write-Host '319 controls followed by two original unloaded recordings and two contact histories through 85 ms. 1,851,392 sensory steps. No new Unity session or live DNNE.'
 }elseif($footLoad){
  Write-Host '317 checks, both saved head histories, then three visible isolated Unity drops. Zero tendon force. No live brain.'
 }elseif($active){
  Write-Host '18 new active controls and 275 retained cases. Prescribed support, free fall, tilt and translation. No Unity or live brain.'
 }elseif($feedback){
  Write-Host '14 mixed feedback controls and 261 retained cases. Prescribed head motion, actual isolated recipient neurons, no Unity or live brain.'
 }else{Write-Host '17 mixed-source/original-owner controls and 244 retained cases. Includes actual isolated receiving neurons; no Unity or live brain.'}
 Write-Host 'Declared input and ownership checks are separate from sensory calibration and standing. This window stays open after its final backup.'
 Save-Status 'preflight';Assert-Package;Stage 'preflight'
 if($costControls){
  Write-Host 'First checking the 22 saved intervals from 56aa59 with both post-step inspections. The original result stays FAILED.'
  Save-Status 'original-peer-recording';Stage 'saved-peer'
  $status['SavedPeerAccountingPassed']=$true
 }
 Invoke-Logged $configuration.DotnetExecutable @('--info') 'dotnet-info.log'
 $build=Join-Path $package 'source/artifacts/motor-epoch-tests'
 Save-Status 'build-tests'
 Invoke-Logged $configuration.DotnetExecutable @('build',(Join-Path $package 'source/tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj'),'-c','Release','--artifacts-path',$build,'--nologo','-v','minimal') 'test-build.log'
 $assembly=Join-Path $build 'bin/NeuralResonanceEngine.DNNE.Tests/release/NeuralResonanceEngine.DNNE.Tests.dll'
 $testBinaries=Capture-Binaries $assembly 'test-binaries.json'
 $probeBuild=Join-Path $package 'source/artifacts/motor-epoch-runtime'
 Save-Status 'build-runtime-fingerprint'
 Invoke-Logged $configuration.DotnetExecutable @('build',(Join-Path $package 'source/tools/NativeMotorBridgeProbe/NativeMotorBridgeProbe.csproj'),'-c','Release','--artifacts-path',$probeBuild,'--nologo','-v','minimal') 'probe-build.log'
 $probe=Join-Path $probeBuild 'bin/NativeMotorBridgeProbe/release/NeuralResonanceEngine.DNNE.Tests.dll'
 $probeBinaries=Capture-Binaries $probe 'probe-binaries.json'
 Invoke-Logged $configuration.DotnetExecutable @($probe,'--runtime-fingerprint',(Join-Path $package 'managed-runtime-before.json')) 'managed-runtime-before.log'
 Stage 'runtime'
 if($costControls){
  $status['TimingControlsAttempted']=$true;Save-Status 'timing-controls'
  Invoke-Logged $configuration.PythonExecutable @('-I','-B',(Join-Path $package 'source/tools/test_feedback_cost.py')) 'timing-controls.log'
  $status['TimingControlsPassed']=$true
 }
 $env:NRE_SYNAPSE_STATE_DIR=Join-Path $package 'isolated-synapses'
 if($sharedSpinal){$env:NRE_SHARED_SPINAL_EVIDENCE=Join-Path $package 'shared-spinal'}
 if($footPeer){$env:NRE_PLANTAR_PEER_EVIDENCE=Join-Path $package 'plantar-peer'}
 if($active){
  $env:NRE_ACTIVE_VESTIBULAR_EVIDENCE=Join-Path $package 'active-evidence'
  [IO.Directory]::CreateDirectory($env:NRE_ACTIVE_VESTIBULAR_EVIDENCE) | Out-Null
 }
 if($feedback){
  $env:NRE_MIXED_FEEDBACK_EVIDENCE=Join-Path $package 'mixed-evidence'
  [IO.Directory]::CreateDirectory($env:NRE_MIXED_FEEDBACK_EVIDENCE) | Out-Null
 }
 $testOutput=Join-Path $package 'test-results';[IO.Directory]::CreateDirectory($testOutput) | Out-Null
 $status.TestExecutionAttempted=$true;Save-Status 'focused-tests'
 Invoke-Logged $configuration.DotnetExecutable @('vstest',$assembly,('/TestCaseFilter:'+$configuration.TestFilter),('/ResultsDirectory:'+$testOutput),'/Logger:trx;LogFileName=focused.trx') 'focused-tests.log'
 Save-Status 'saved-accounting';Stage 'check-tests'
 $status.ComponentChecksPassed=$true;$status['PassedTests']=$total
 if($sharedSpinal){
  Save-Status 'shared-spinal-accounting';Stage 'analyse'
  $summary=Get-Content (Join-Path $package 'shared-spinal.json') -Raw | ConvertFrom-Json
  if(-not $summary.accountingPassed -or -not $summary.partitionPreserved){throw 'Incomplete paired spinal study.'}
  $status['SharedSpinalAccountingPassed']=$true
  if($footPeer){
   $peerResult=Get-Content (Join-Path $package 'plantar-peer.json') -Raw | ConvertFrom-Json
   if(-not $peerResult.accountingPassed -or $peerResult.intervals -ne 22 -or $peerResult.received -ne 1){throw 'Incomplete plantar peer evidence.'}
   $status['PlantarPeerAccountingPassed']=$true
  }
 }elseif($tissue){
  $status['PlantarTransferAttempted']=$true;Save-Status 'plantar-transfer'
  Invoke-Logged $configuration.DotnetExecutable @($probe,'--plantar-transfer',(Join-Path $package 'input'),(Join-Path $package 'transfer')) 'transfer.log'
  Save-Status 'plantar-transfer-accounting';Stage 'analyse'
  $summary=Get-Content (Join-Path $package 'transfer-analysis.json') -Raw | ConvertFrom-Json
  if(-not $summary.accountingPassed -or @($summary.cases.PSObject.Properties.Name).Count -ne $configuration.ExpectedHistories){throw 'Incomplete tissue relay accounting.'}
  $status['PlantarTransferAccountingPassed']=$true
 }elseif($transferStudy){
  $status['TransferAttempted']=$true;Save-Status 'sensory-transfer'
  Invoke-Logged $configuration.DotnetExecutable @($probe,'--vestibular-transfer',(Join-Path $package 'input'),(Join-Path $package 'transfer')) 'transfer.log'
  Save-Status 'transfer-accounting';Stage 'analyse'
  $summary=Get-Content (Join-Path $package 'transfer-analysis.json') -Raw | ConvertFrom-Json
  if(-not $summary.accountingPassed -or $summary.steps -ne $configuration.ExpectedSensorySteps){throw 'Incomplete transfer accounting.'}
  $status['TransferAccountingPassed']=$true
 }elseif($currentStudy){
  $status['AfferentCurrentAttempted']=$true;Save-Status 'isolated-current'
  Invoke-Logged $configuration.DotnetExecutable @($probe,'--isolated-afferent-current',(Join-Path $package 'input/protocol/inputs/sensory.json'),(Join-Path $package 'schedule.json'),(Join-Path $package 'current')) 'current.log'
  Save-Status 'current-accounting';Stage 'analyse'
  $summary=Get-Content (Join-Path $package 'current-analysis.json') -Raw | ConvertFrom-Json
  $status['CurrentAccountingPassed']=$summary.accountingPassed
  $status['SelectiveCrossingObserved']=$summary.selectiveCrossingObserved
 }elseif($plantarIngress){
  $status['PlantarIngressAttempted']=$true;Save-Status 'spinal-contact-replay'
  Invoke-Logged $configuration.DotnetExecutable @($probe,'--prescribed-plantar-ingress',(Join-Path $package 'input'),(Join-Path $package 'relay')) 'relay.log'
  Save-Status 'spinal-contact-accounting';Stage 'analyse'
  $status['PlantarIngressPassed']=$true
 }
 if($merkel){
  $status['MerkelAttempted']=$true;Save-Status 'prescribed-stress'
  Invoke-Logged $configuration.DotnetExecutable @($probe,'--prescribed-merkel-stress',(Join-Path $package 'stimuli.json'),(Join-Path $package 'fibre')) 'fibre.log'
  Save-Status 'independent-fibre-reference';Stage 'analyse'
  $status['MerkelNumericsPassed']=$true
 }
 if($plantar){
  $status['SavedPlantarAttempted']=$true;Save-Status 'paired-foot-input'
  Invoke-Logged $configuration.DotnetExecutable @($probe,'--saved-plantar-input',(Join-Path $package 'inputs'),(Join-Path $package 'plantar')) 'paired.log'
  Save-Status 'plantar-analysis';Stage 'analyse'
  $status['PlantarAccountingPassed']=$true
 }
 if($loadReplay){
  $status['SavedReplayAttempted']=$true
  $results=Join-Path $package 'replay'
  [IO.Directory]::CreateDirectory($results) | Out-Null
  foreach($caseName in @('sensory-8192','sensory-16384','drop','half-step')){
   Save-Status ('saved-head-'+$caseName)
   Invoke-Logged $configuration.DotnetExecutable @($probe,'--replay-vestibular-head',(Join-Path $package 'saved/native'),$caseName,(Join-Path $results $caseName)) ($caseName+'.log')
   Stage ('analyse-'+$caseName)
  }
  Save-Status 'load-replay-analysis'
  Stage 'analyse'
  $status['SavedReplayAccountingPassed']=$true
 }
 if($footLoad){
  $status['NativeProbeAttempted']=$true;Save-Status 'passive-drop'
  $player=Join-Path $package $configuration.PlayerRelativePath
  Invoke-Logged $configuration.DotnetExecutable @($probe,'--passive-foot-load',$player,(Join-Path $package 'preserved/native'),(Join-Path $package 'native')) 'capture.log'
  $status.NativeUnityExecuted=$true;Save-Status 'foot-load-analysis'
  Stage 'analyse'
  $status['FootLoadChecksPassed']=$true
 }
 $status.Status='DIAGNOSTICS_COMPLETE';$status.ExitCode=0
}catch{
 $status.Status='FAILED';$status.ExitCode=1;$status['Error']=$_.Exception.ToString();Write-Host ('FAILED: '+$_.Exception.Message) -ForegroundColor Red
}finally{
 if($status.Status -eq 'RUNNING'){$status.Status='INTERRUPTED';$status.ExitCode=2}
 Save-Status 'preservation'
 try{Stage 'preflight';Assert-Package
  foreach($entry in @($testBinaries)+@($probeBinaries)){if((Sha $entry.Path) -ne $entry.Sha256){throw ('Built binary changed: '+$entry.Path)}}
  $status['FrozenSourceAndBinariesPreserved']=$true
 }catch{$status.Status='FAILED';$status.ExitCode=1;$status['PreservationError']=$_.Exception.ToString()}
 if($probe -and (Test-Path -LiteralPath (Join-Path $package 'managed-runtime-before.json'))){
  try{
   Invoke-Logged $configuration.DotnetExecutable @($probe,'--runtime-fingerprint',(Join-Path $package 'managed-runtime-after.json')) 'managed-runtime-after.log'
   if((Sha (Join-Path $package 'managed-runtime-before.json')) -ne (Sha (Join-Path $package 'managed-runtime-after.json'))){throw 'Selected managed runtime changed.'}
   $status['ManagedRuntimePreserved']=$true
  }catch{$status.Status='FAILED';$status.ExitCode=1;$status['RuntimeError']=$_.Exception.ToString()}
 }
 $status['CompletedUtc']=[DateTime]::UtcNow.ToString('o')
 if($transcribing){Stop-Transcript | Out-Null}
 Save-Status 'complete-before-backup'
 try{& (Join-Path $package 'backup-run.ps1') -Source $package -Destination $configuration.BackupDestination;if(-not $?){throw 'Backup failed.'}}
 catch{$status.Status='FAILED';$status.ExitCode=1;$status['BackupError']=$_.Exception.ToString();Save-Status 'backup-failed';Write-Host ('BACKUP FAILED: '+$_.Exception.Message) -ForegroundColor Red}
 if($LaunchTaskName){Unregister-ScheduledTask -TaskName $LaunchTaskName -Confirm:$false -ErrorAction SilentlyContinue}
 Write-Host ('========== '+$status.Status+' ==========') -ForegroundColor Cyan
 Write-Host ('Results: '+$package)
 if($costControls){
  Write-Host 'Tell Orion the feedback cost controls result. These checks cover instrumentation only. No native timing or standing result.'
 }elseif($footPeer){
  Write-Host 'Tell Orion the foot timing and spinal delivery result. This used a prescribed body. Unity feedback and standing remain unqualified.'
 }elseif($sharedSpinal){
  Write-Host 'Tell Orion the shared spinal result. Prescribed touch and nucleus inputs, motor recruitment and standing are separate.'
 }elseif($tissue){
  Write-Host 'Tell Orion the saved foot-to-spinal result. Stress sensitivity, nerve firing, physiological calibration and standing are separate.'
 }elseif($transferStudy){
  Write-Host 'Tell Orion the hair cell and nerve current result. Recorded transfer, transmitter release, physiological firing and standing are separate.'
 }elseif($currentStudy){
  Write-Host 'Tell Orion the vestibular nerve current result. Electrical excitability, natural sensory firing and standing are separate.'
 }elseif($plantarIngress){
  Write-Host 'Tell Orion the touch-to-spinal result. Original event delivery, physiological transfer, muscle feedback and Avatar standing are separate.'
 }elseif($merkel){
  Write-Host 'Tell Orion the touch nerve result. Prescribed internal stress, human sole calibration and Avatar standing are separate.'
 }elseif($plantar){
  Write-Host 'Tell Orion the saved foot load and impulse result. Input delivery, sensory firing and Avatar standing are separate.'
 }elseif($loadReplay){
  Write-Host 'Tell Orion the saved foot-contact sensory result. Recorded input and cell responses are separate from live control or standing.'
 }elseif($footLoad){
  Write-Host 'Tell Orion the passive foot-load result. Contact and head motion are separate from sensory firing and standing.'
 }elseif($active){
  Write-Host 'Tell Orion the active vestibular cell result. Prescribed motion and active membrane transfer are separate from native Unity control and standing.'
 }elseif($feedback){
  Write-Host 'Tell Orion the mixed vestibular feedback result. This checks delivery to the brainstem and spinal cord. Physiological firing and standing remain unqualified.'
 }else{Write-Host 'Tell Orion the mixed vestibular/nucleus outcome. Original event/contact delivery, coupled accuracy, physiological firing and Avatar standing are separate.'}
}
