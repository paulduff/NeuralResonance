param([Parameter(Mandatory=$true)][string]$PackageDirectory,[switch]$InWindow,[string]$LaunchTaskName='')
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '_start-dnne-project.ps1')
$package=(Resolve-Path -LiteralPath $PackageDirectory).Path
$configuration=Get-Content -LiteralPath (Join-Path $package 'configuration.json') -Raw | ConvertFrom-Json
$editor=($configuration.PSObject.Properties.Name -contains 'EditorSupportStudy') -and [bool]$configuration.EditorSupportStudy
if($editor -eq [bool]$configuration.PlantarPointStudy -or -not $configuration.NoLiveMonitoring){throw 'Wrong foot-load study.'}
$placement=($configuration.PSObject.Properties.Name -contains 'PlacementStudy') -and [bool]$configuration.PlacementStudy
if($editor){
 if($placement -or $configuration.ExpectedTestCases -ne 17 -or $configuration.ExpectedRendererCases -ne 12){throw 'Incomplete editor checks.'}
 $studyScript='source/tools/editor_support_study.py'
}elseif($placement){
 if($configuration.ExpectedTestCases -ne 266 -or $configuration.ExpectedEndpoints -ne 355){throw 'Incomplete sole placement study.'}
 $studyScript='source/tools/sole_start_study.py'
 $probeMode='--initial-sole-load'
}else{
 if($configuration.ExpectedTestCases -ne 250 -or $configuration.ExpectedEndpoints -ne 203){throw 'Incomplete point study.'}
 $studyScript='source/tools/plantar_point_study.py'
 $probeMode='--plantar-point-load'
}
$total=$configuration.ExpectedTestCases
function Sha([string]$Path){(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash}
function Assert-Package {
 foreach($entry in $configuration.PackageFiles){if((Sha (Join-Path $package $entry.Path)) -ne $entry.Sha256){throw ('Frozen input changed: '+$entry.Path)}}
 $third=if($editor){'Node'}else{'Unity'}
 foreach($name in @('Python','Dotnet',$third)){if((Sha $configuration.($name+'Executable')) -ne $configuration.($name+'ExecutableSha256')){throw ($name+' executable changed.')}}
}
if(-not $InWindow){
 if(Test-Path -LiteralPath (Join-Path $package 'launch.json')){throw 'Already launched; use a fresh package.'}
 $manifest=Get-Content -LiteralPath (Join-Path $package 'backup-manifest.json') -Raw | ConvertFrom-Json
 if($manifest.Destination -ne $configuration.BackupDestination -or (Sha (Join-Path $package 'backup-manifest.json')) -ne (Sha (Join-Path $configuration.BackupDestination 'backup-manifest.json'))){throw 'Initial backup identities differ.'}
 foreach($entry in $manifest.Files){foreach($directory in @($package,$configuration.BackupDestination)){
  if((Sha (Join-Path $directory $entry.Path)) -ne $entry.Sha256){throw ('Initial source/backup differs: '+$entry.Path)}
 }}
 Assert-Package
 $prefix=if($editor){'DNNE-Editor-Support-'}else{'DNNE-Plantar-Points-'}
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
function Copy-Tree([string]$Source,[string]$Destination){
 if(Test-Path -LiteralPath $Destination){throw ('Copy destination exists: '+$Destination)}
 [IO.Directory]::CreateDirectory($Destination) | Out-Null
 foreach($path in [IO.Directory]::EnumerateFiles($Source,'*',[IO.SearchOption]::AllDirectories)){
  $target=Join-Path $Destination ($path.Substring($Source.Length).TrimStart('\','/'))
  [IO.Directory]::CreateDirectory((Split-Path $target -Parent)) | Out-Null
  [IO.File]::Copy($path,$target,$false)
  if((Sha $path) -ne (Sha $target)){throw ('Copy differs: '+$path)}
 }
}
$status=[ordered]@{Status='RUNNING';ExitCode=$null;Revision=$configuration.Revision;NoLiveMonitoring=$true;TestExecutionAttempted=$false;ComponentChecksPassed=$false;NativeUnityExecuted=$false;LiveBrainAccessed=$false;OldSavesLoaded=$false;IndependentCoupledAccuracyQualified=$false;PhysiologicalFiringQualified=$false;StandingQualified=$false}
$statusPath=Join-Path $package 'window-status.json';$transcribing=$false;$testBinaries=@();$probeBinaries=@();$playerFiles=@();$probe=$null
if(Test-Path -LiteralPath $statusPath){throw 'Refusing to overwrite an earlier run.'}
function Save-Status([string]$Name){$status['Stage']=$Name;$status | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $statusPath -Encoding UTF8}
try{
 Start-Transcript -Path (Join-Path $package 'powershell.log') | Out-Null;$transcribing=$true
 $Host.UI.RawUI.WindowTitle=if($editor){'Editor | foot loads and body sample ownership'}elseif($placement){'Avatar | paused floor placement | isolated Unity'}else{'Avatar | individual foot contacts | isolated Unity'}
 Write-Host ('Results: '+$package) -ForegroundColor Cyan
 if($editor){Write-Host "$total focused tests and 12 editor display checks. Local fixtures only. No live world or DNNE."}
 else{Write-Host "$total focused tests and 8 Avatar build controls. Paused isolated Unity with zero tendon tension. No live DNNE."}
 if($placement){Write-Host 'Two original drops, two floor-level starts at matched step sizes and one repeat. No posture assistance.'}
 Save-Status 'preflight';Assert-Package;Stage 'preflight'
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
 $env:NRE_SYNAPSE_STATE_DIR=Join-Path $package 'isolated-synapses'
 if($editor){
  Save-Status 'editor-display'
  Invoke-Logged $configuration.NodeExecutable @('--experimental-default-type=module',(Join-Path $package 'source/tools/test-world-support.mjs')) 'editor.log'
  Stage 'check-renderer'
  $status['PassedRendererCases']=12
 }
 $testOutput=Join-Path $package 'test-results';[IO.Directory]::CreateDirectory($testOutput) | Out-Null
 $status.TestExecutionAttempted=$true;Save-Status 'focused-tests'
 Invoke-Logged $configuration.DotnetExecutable @('vstest',$assembly,('/TestCaseFilter:'+$configuration.TestFilter),('/ResultsDirectory:'+$testOutput),'/Logger:trx;LogFileName=focused.trx') 'focused-tests.log'
 Save-Status 'saved-accounting';Stage 'check-tests'
 $status.ComponentChecksPassed=$true;$status['PassedTests']=$total
 if(-not $editor){
 Save-Status 'unity-input-checks'
 Invoke-Logged $configuration.PythonExecutable @('-I','-B',(Join-Path $package 'source/tools/test_unity_avatar_inputs.py')) 'avatar-input-controls.log'
 if(-not (Select-String -LiteralPath (Join-Path $package 'avatar-input-controls.log') -Pattern '^Ran 8 tests in ' -Quiet)){throw 'Required eight Avatar build-input controls incomplete.'}
 $status['PassedAvatarBuildInputChecks']=8
 Save-Status 'unity-build'
 $workProject=Join-Path $configuration.UnityBuildWorkspace 'UnityWorld'
 Copy-Tree (Join-Path $package 'source/UnityWorld') $workProject
 $playerOutput=Join-Path $package 'player';[IO.Directory]::CreateDirectory($playerOutput) | Out-Null
 Write-Host 'Building a separate Unity player for individual plantar contact impulses...' -ForegroundColor Cyan
 $priorOutput=[Environment]::GetEnvironmentVariable('NRE_UNITY_OUTPUT','Process')
 try{
  [Environment]::SetEnvironmentVariable('NRE_UNITY_OUTPUT',$playerOutput,'Process')
  $arguments=@('-batchmode','-nographics','-projectPath',$workProject,'-executeMethod','Nre.UnityWorld.Editor.WorldBuild.BuildWindows','-quit','-logFile',(Join-Path $playerOutput 'build.log'))
  $editorProcess=Start-Process -FilePath $configuration.UnityExecutable -ArgumentList (($arguments | ForEach-Object {ConvertTo-ProcessArgument $_}) -join ' ') -WorkingDirectory $workProject -WindowStyle Hidden -PassThru
  if(-not $editorProcess.WaitForExit(1800000)){$editorProcess.Kill();$editorProcess.WaitForExit();throw 'Dedicated Unity build exceeded 30 minutes.'}
  $status['UnityEditorExitCode']=$editorProcess.ExitCode
  if($editorProcess.ExitCode -ne 0){
   $buildLog=Join-Path $playerOutput 'build.log'
   if((Test-Path -LiteralPath $buildLog) -and (Select-String -LiteralPath $buildLog -SimpleMatch 'No valid Unity Editor license found' -Quiet)){
    $status['UnityBuildFailureKind']='LicenseUnavailable'
    throw ('Unity Editor exited '+$editorProcess.ExitCode+': no valid Editor licence. Open Unity Hub, sign in if required, and refresh Settings > Licenses. No native case was run; keep this saved failure for review.')
   }
   $status['UnityBuildFailureKind']='EditorBuildFailure'
   throw ('Unity build failed (Editor exit '+$editorProcess.ExitCode+'); inspect saved build.log.')
  }
 }finally{[Environment]::SetEnvironmentVariable('NRE_UNITY_OUTPUT',$priorOutput,'Process')}
 $buildResult=Get-Content -LiteralPath (Join-Path $playerOutput 'build-result.json') -Raw | ConvertFrom-Json
 if($buildResult.result -ne 'Succeeded' -or $buildResult.errors -ne 0){throw 'Native Unity build did not succeed.'}
 $sourceUnity=Join-Path $package 'source/UnityWorld'
 foreach($file in Get-ChildItem -LiteralPath $sourceUnity -Filter '*.cs' -Recurse -File){
  $relative=$file.FullName.Substring($sourceUnity.Length).TrimStart('\','/')
  if((Sha $file.FullName) -ne (Sha (Join-Path $workProject $relative))){throw ('Compiled Unity source changed: '+$relative)}
 }
 foreach($folder in @('Assets','Packages','ProjectSettings')){Copy-Tree (Join-Path $workProject $folder) (Join-Path $package ('built-project/'+$folder))}
 $player=Join-Path $playerOutput 'DNNE Unity World.exe';$playerFiles=Capture-Binaries $player 'player-files.json';$status['UnityBuildSucceeded']=$true
 $status['NativeProbeAttempted']=$true;Save-Status 'point-capture'
 Invoke-Logged $configuration.DotnetExecutable @($probe,$probeMode,$player,(Join-Path $package 'prior/preserved/native'),(Join-Path $package 'native')) 'capture.log'
 $status.NativeUnityExecuted=$true;Save-Status 'point-accounting'
 Stage 'analyse'
 $status['PointAccountingPassed']=$true
 if($placement){
  $support=Get-Content -Raw -LiteralPath (Join-Path $package 'sole-start.json') | ConvertFrom-Json
  $status['InitialPlacementPassed']=$support.mechanicalChecksPassed
  $status['EarlyBilateralInputSupported']=$support.earlyBilateralInputSupported
 }
 }
 $status.Status='DIAGNOSTICS_COMPLETE';$status.ExitCode=0
}catch{
 $status.Status='FAILED';$status.ExitCode=1;$status['Error']=$_.Exception.ToString();Write-Host ('FAILED: '+$_.Exception.Message) -ForegroundColor Red
}finally{
 if($status.Status -eq 'RUNNING'){$status.Status='INTERRUPTED';$status.ExitCode=2}
 # A later failed placement may follow several complete player sessions.
 $native=Join-Path $package 'native'
 try{
  if(Test-Path -LiteralPath $native -PathType Container){
   $sessions=@(Get-ChildItem -LiteralPath $native -Directory | Where-Object {
    (Test-Path -LiteralPath (Join-Path $_.FullName 'tendon-bridge/configuration.json') -PathType Leaf) -or
    (Test-Path -LiteralPath (Join-Path $_.FullName 'player.log') -PathType Leaf)
   } | Select-Object -ExpandProperty Name)
   $status['NativePlayerSessions']=$sessions
   if($sessions.Count -gt 0){$status.NativeUnityExecuted=$true}
  }
 }catch{$status.Status='FAILED';$status.ExitCode=1;$status['PlayerInventoryError']=$_.Exception.ToString()}
 Save-Status 'preservation'
 try{Stage 'preflight';Assert-Package
  foreach($entry in @($testBinaries)+@($probeBinaries)+@($playerFiles)){if((Sha $entry.Path) -ne $entry.Sha256){throw ('Built binary changed: '+$entry.Path)}}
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
 if($editor){Write-Host 'Tell Orion the editor support display result. Local readings and display checks do not establish standing.'}
 elseif($placement){Write-Host 'Tell Orion the initial floor contact result. Early loading, neuronal control and standing are separate.'}
 else{Write-Host 'Tell Orion the individual foot contact result. Mechanical load, sensory firing and standing are separate.'}
}
