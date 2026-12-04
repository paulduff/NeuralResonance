param([Parameter(Mandatory=$true)][string]$PackageDirectory,[switch]$InWindow,[string]$LaunchTaskName='')
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '_start-dnne-project.ps1')
$package=(Resolve-Path -LiteralPath $PackageDirectory).Path
$configuration=Get-Content -LiteralPath (Join-Path $package 'configuration.json') -Raw | ConvertFrom-Json
if(-not $configuration.NoLiveMonitoring -or -not $configuration.RoutedRefinementStudy -or $configuration.Cases.Count -ne 7){throw 'Unexpected native routed protocol.'}
$expectedLevels=if($configuration.FinerRefinement){3}else{4}
if($configuration.Levels.Count -ne $expectedLevels -or $configuration.ExpectedTestCases -ne 13){throw 'Unexpected refinement matrix.'}
function Sha([string]$Path){(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash}
function Assert-Package {
 foreach($entry in $configuration.PackageFiles){if((Sha (Join-Path $package $entry.Path)) -ne $entry.Sha256){throw ('Frozen input changed: '+$entry.Path)}}
 foreach($name in @('Unity','Python','Dotnet')){if((Sha $configuration.($name+'Executable')) -ne $configuration.($name+'ExecutableSha256')){throw ($name+' executable changed.')}}
}
if(-not $InWindow){
 if(Test-Path -LiteralPath (Join-Path $package 'launch.json')){throw 'Already launched; use a fresh package.'}
 $manifest=Get-Content -LiteralPath (Join-Path $package 'backup-manifest.json') -Raw | ConvertFrom-Json
 if($manifest.Destination -ne $configuration.BackupDestination -or (Sha (Join-Path $package 'backup-manifest.json')) -ne (Sha (Join-Path $configuration.BackupDestination 'backup-manifest.json'))){throw 'Initial backup identities differ.'}
 foreach($entry in $manifest.Files){foreach($directory in @($package,$configuration.BackupDestination)){
  if((Sha (Join-Path $directory $entry.Path)) -ne $entry.Sha256){throw ('Initial source/backup differs: '+$entry.Path)}
 }}
 Assert-Package
 $taskName='DNNE-Routed-Refinement-'+[Guid]::NewGuid().ToString('N').Substring(0,12)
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
function Capture-Binaries([string]$Assembly,[string]$Name){
 $files=@(Get-ChildItem -LiteralPath (Split-Path $Assembly -Parent) -File -Recurse | Sort-Object FullName)
 $entries=[Collections.Generic.List[object]]::new()
 foreach($file in $files){$entries.Add([ordered]@{Path=$file.FullName;Sha256=Sha $file.FullName})}
 ConvertTo-Json -InputObject $entries.ToArray() -Depth 5 | Set-Content -LiteralPath (Join-Path $package $Name) -Encoding UTF8
 return $entries.ToArray()
}
function Stage([string]$Name){Invoke-Logged $configuration.PythonExecutable @('-I','-B',(Join-Path $package 'source/tools/routed_refinement_study.py'),$Name,$package) ($Name+'.log')}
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
$status=[ordered]@{Status='RUNNING';ExitCode=$null;Revision=$configuration.Revision;NoLiveMonitoring=$true;
 NativeUnityExecuted=$false;GeometryFixturesOnly=$true;LiveBrainAccessed=$false;OldSavesLoaded=$false;
 IndependentCoupledTrajectoryQualified=$false;AnatomicalCalibrationQualified=$false;NeuronalAuthorityQualified=$false;AvatarStandingQualified=$false}
$statusPath=Join-Path $package 'window-status.json';$transcribing=$false;$playerFiles=@();$testBinaries=@();$probeBinaries=@();$probe=$null
if(Test-Path -LiteralPath $statusPath){throw 'Refusing to overwrite an earlier run.'}
try {
 Start-Transcript -Path (Join-Path $package 'powershell.log') | Out-Null;$transcribing=$true
 $Host.UI.RawUI.WindowTitle='DNNE native hinge motion - '+($configuration.Subdivisions -join ' / ')+' subdivisions'
 Write-Host ('Results: '+$package) -ForegroundColor Cyan
 Write-Host ($configuration.ExpectedNativeCases.ToString()+' native cases / '+$configuration.ExpectedPhysicalSteps.ToString()+' physical steps; identical force pulse times and duration. Original failure and bounds retained. This window stays open after backup.')
 $status | ConvertTo-Json | Set-Content -LiteralPath $statusPath -Encoding UTF8
 Assert-Package;Stage 'preflight'
 Invoke-Logged $configuration.DotnetExecutable @('--info') 'dotnet-info.log'
 $build=Join-Path $package 'source/artifacts/motor-epoch-tests'
 Invoke-Logged $configuration.DotnetExecutable @('build',(Join-Path $package 'source/tests/NeuralResonanceEngine.DNNE.Tests/NeuralResonanceEngine.DNNE.Tests.csproj'),'-c','Release','--artifacts-path',$build,'--nologo','-v','minimal') 'test-build.log'
 $assembly=Join-Path $build 'bin/NeuralResonanceEngine.DNNE.Tests/release/NeuralResonanceEngine.DNNE.Tests.dll'
 $testBinaries=Capture-Binaries $assembly 'test-binaries.json'
 $probeBuild=Join-Path $package 'source/artifacts/motor-epoch-runtime'
 Invoke-Logged $configuration.DotnetExecutable @('build',(Join-Path $package 'source/tools/NativeMotorBridgeProbe/NativeMotorBridgeProbe.csproj'),'-c','Release','--artifacts-path',$probeBuild,'--nologo','-v','minimal') 'probe-build.log'
 $probe=Join-Path $probeBuild 'bin/NativeMotorBridgeProbe/release/NeuralResonanceEngine.DNNE.Tests.dll'
 $probeBinaries=Capture-Binaries $probe 'probe-binaries.json'
 Invoke-Logged $configuration.DotnetExecutable @($probe,'--runtime-fingerprint',(Join-Path $package 'managed-runtime-before.json')) 'managed-runtime-before.log'
 Stage 'runtime'
 $env:NRE_SYNAPSE_STATE_DIR=Join-Path $package 'isolated-synapses'
 $testOutput=Join-Path $package 'test-results';[IO.Directory]::CreateDirectory($testOutput) | Out-Null
 $status['TestExecutionAttempted']=$true
 Invoke-Logged $configuration.DotnetExecutable @('vstest',$assembly,('/TestCaseFilter:'+$configuration.TestFilter),('/ResultsDirectory:'+$testOutput),'/Logger:trx;LogFileName=focused.trx') 'focused-tests.log'
 Stage 'check-tests';$status['PassedManagedChecks']=13
 Stage 'controls';$status['PassedAnalyticControls']=18
 Invoke-Logged $configuration.PythonExecutable @('-I','-B',(Join-Path $package 'source/tools/test_unity_avatar_inputs.py')) 'avatar-input-controls.log'
 if(-not (Select-String -LiteralPath (Join-Path $package 'avatar-input-controls.log') -Pattern '^Ran 8 tests in ' -Quiet)){throw 'Required eight Avatar build-input controls incomplete.'}
 $status['PassedAvatarBuildInputChecks']=8;$status['ReusedManagedGeometryCases']=169
 $workProject=Join-Path $configuration.UnityBuildWorkspace 'UnityWorld'
 Copy-Tree (Join-Path $package 'source/UnityWorld') $workProject
 $playerOutput=Join-Path $package 'player';[IO.Directory]::CreateDirectory($playerOutput) | Out-Null
 Write-Host 'Building a separate Unity player for matched native hinge timesteps...' -ForegroundColor Cyan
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
 $status.NativeUnityExecuted=$true;$status | ConvertTo-Json | Set-Content -LiteralPath $statusPath -Encoding UTF8
 $exits=[Collections.Generic.List[object]]::new()
 foreach($level in $configuration.Levels){
 foreach($case in $configuration.Cases){
  $relative='native/'+$level+'/'+$case
  $output=Join-Path $package $relative
  if(Test-Path -LiteralPath $output){throw ('Native case already exists: '+$case)}
  [IO.Directory]::CreateDirectory($output) | Out-Null
  Write-Host ('NATIVE HINGE REFINEMENT '+$level+' '+$case) -ForegroundColor Cyan
  $arguments=@('-batchmode','-nographics','--neuronal-muscle-qualify','1','--native-routed-case',$case,'--output',$output,'-logFile',(Join-Path $output 'player.log'))
  if($level -ne 'legacy'){$arguments+=@('--native-routed-pose','bent-knees','--native-routed-substeps',$level.Substring(1))}
  $process=Start-Process -FilePath $player -ArgumentList (($arguments | ForEach-Object {ConvertTo-ProcessArgument $_}) -join ' ') -WorkingDirectory $output -WindowStyle Hidden -PassThru
  $timedOut=-not $process.WaitForExit(180000)
  if($timedOut){$process.Kill();$process.WaitForExit()}
  $exits.Add([ordered]@{Level=$level;Case=$case;ExitCode=$process.ExitCode;TimedOut=$timedOut;CompletedUtc=[DateTime]::UtcNow.ToString('o')})
 }
 }
 ConvertTo-Json -InputObject $exits.ToArray() -Depth 5 | Set-Content -LiteralPath (Join-Path $package 'native-exits.json') -Encoding UTF8
 if(@($exits | Where-Object {$_.TimedOut -or $_.ExitCode -ne 0}).Count){throw 'At least one isolated native case failed; inspect saved native case reports and player logs.'}
 Stage 'analyse'
 $analysis=Get-Content -LiteralPath (Join-Path $package 'analysis.json') -Raw | ConvertFrom-Json
 if(-not $analysis.acquisitionAndAccountingPassed){throw 'Native capture/accounting incomplete.'}
 $status['NativeAccountingPassed']=$true;$status['FinestOriginalIdealHingeBoundsPassed']=$analysis.finestIdealHingeBoundsPassed
 $status.Status='DIAGNOSTICS_COMPLETE';$status.ExitCode=0
}catch{
 $status.Status='FAILED';$status.ExitCode=1;$status['Error']=$_.Exception.ToString();Write-Host ('FAILED: '+$_.Exception.Message) -ForegroundColor Red
}finally{
 if($status.Status -eq 'RUNNING'){$status.Status='INTERRUPTED';$status.ExitCode=2}
 try{
  Stage 'preflight';Assert-Package
  foreach($entry in @($playerFiles)+@($testBinaries)+@($probeBinaries)){if((Sha $entry.Path) -ne $entry.Sha256){throw ('Executed binary changed: '+$entry.Path)}}
  $status['FrozenInputsPreserved']=$true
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
 $status | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $statusPath -Encoding UTF8
 try{& (Join-Path $package 'backup-run.ps1') -Source $package -Destination $configuration.BackupDestination;if(-not $?){throw 'Backup failed.'}}
 catch{$status.Status='FAILED';$status.ExitCode=1;$status['BackupError']=$_.Exception.ToString();$status | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $statusPath -Encoding UTF8;Write-Host ('BACKUP FAILED: '+$_.Exception.Message) -ForegroundColor Red}
 if($LaunchTaskName){Unregister-ScheduledTask -TaskName $LaunchTaskName -Confirm:$false -ErrorAction SilentlyContinue}
 Write-Host ('========== '+$status.Status+' ==========') -ForegroundColor Cyan
 Write-Host ('Results: '+$package)
 Write-Host 'Tell Orion the native hinge refinement outcome. Matched timestep trends, native kinematic consistency, coupled accuracy, physiological control and Avatar standing are separate. Original moving-knee failure remains FAILED.'
}
