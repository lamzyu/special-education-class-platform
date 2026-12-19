param([switch]$NoOpen)

$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$runtime = Join-Path $project '.desktop-runtime'
$python = Join-Path $project '.venv\Scripts\python.exe'
$node = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe'
$vite = Join-Path $project 'frontend\node_modules\vite\bin\vite.js'
$pgBin = Join-Path $env:USERPROFILE 'Documents\Codex\2026-11-12\ni\work\postgresql-17-test\pgsql\bin'
$pgData = Join-Path $runtime 'postgres-data'
$statePath = Join-Path $runtime 'services.json'
$envPath = Join-Path $project '.env'
$dbPort = 55439
$site = 'http://127.0.0.1:5183/'
New-Item -ItemType Directory -Path $runtime -Force | Out-Null
$started = @()

function Get-ConfigValue([string]$name) {
    $line = Get-Content -LiteralPath $envPath -Encoding UTF8 |
        Where-Object { $_ -match ('^\s*' + [regex]::Escape($name) + '=') } |
        Select-Object -First 1
    if (-not $line) { throw "配置缺少 $name，请检查最新版 .env。" }
    return ($line -split '=', 2)[1].Trim()
}

function Test-Listener([int]$port) {
    return [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1)
}

function Test-Healthy([string]$url) {
    try { return (Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 3).StatusCode -eq 200 }
    catch { return $false }
}

function Stop-RegisteredServices($processes) {
    foreach ($saved in $processes) {
        $process = Get-Process -Id $saved.id -ErrorAction SilentlyContinue
        if (-not $process) { continue }
        if ($process.StartTime.ToUniversalTime().Ticks -ne $saved.started) {
            throw '新版服务进程已变化，请重新启动入口。'
        }
        # The Python launcher can have a child process that holds the port.
        & taskkill.exe /PID $saved.id /T /F *> $null
        if ($LASTEXITCODE -ne 0 -and (Get-Process -Id $saved.id -ErrorAction SilentlyContinue)) {
            throw "无法停止新版服务进程 $($saved.id)。"
        }
    }
}

function Start-Hidden([string]$file, [string[]]$arguments, [string]$name) {
    $process = Start-Process -FilePath $file -ArgumentList $arguments -WorkingDirectory $project `
        -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtime "$name.out.log") `
        -RedirectStandardError (Join-Path $runtime "$name.err.log") -PassThru
    $script:started += $process
    return $process
}

try {
    foreach ($path in @($project, $envPath, $python, $node, $vite, (Join-Path $pgBin 'pg_ctl.exe'))) {
        if (-not (Test-Path -LiteralPath $path)) { throw "启动文件不存在：$path" }
    }
    $envHash = (Get-FileHash -LiteralPath $envPath -Algorithm SHA256).Hash
    $dbUser = Get-ConfigValue 'POSTGRES_USER'
    $dbPassword = Get-ConfigValue 'POSTGRES_PASSWORD'
    $dbName = Get-ConfigValue 'POSTGRES_DB'
    if ($dbName -notmatch '^[A-Za-z_][A-Za-z0-9_]*$') { throw '数据库名格式无效，请检查 .env。' }
    $originalUrl = Get-ConfigValue 'DATABASE_URL'
    if ($originalUrl -notmatch '@127\.0\.0\.1:55433/') {
        throw '最新版 DATABASE_URL 已变更，请先核对数据库配置。'
    }
    if (Test-Path -LiteralPath $statePath) {
        $state = Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 | ConvertFrom-Json
        $owned = $true
        foreach ($saved in $state.processes) {
            $process = Get-Process -Id $saved.id -ErrorAction SilentlyContinue
            if (-not $process -or $process.StartTime.ToUniversalTime().Ticks -ne $saved.started) {
                $owned = $false
                break
            }
        }
        if ($owned -and $state.processes.Count -eq 4) {
            if ($state.envHash -ne $envHash) {
                Write-Host '检测到新版配置变化，正在重新加载应用服务。'
                Stop-RegisteredServices $state.processes
            } elseif ((Test-Healthy 'http://127.0.0.1:8022/ready') -and
                (Test-Healthy 'http://127.0.0.1:8023/health') -and (Test-Healthy $site)) {
                Write-Host '最新版已在运行。'
                if (-not $NoOpen) { Start-Process $site }
                exit 0
            }
        }
    }
    foreach ($port in 5183, 5184, 8022, 8023) {
        if (Test-Listener $port) { throw "端口 $port 已被占用，请先关闭占用该端口的程序。" }
    }

    $env:DATABASE_URL = $originalUrl -replace '@127\.0\.0\.1:55433/', "@127.0.0.1:$dbPort/"
    $env:PGPASSWORD = $dbPassword
    $env:AGENT_GATEWAY_URL = 'http://127.0.0.1:8023'
    $env:PYTHONIOENCODING = 'utf-8'
    $env:PYTHONPATH = (Join-Path $project 'backend\src') + ';' +
        (Join-Path $project 'agent-service\src') + ';' + (Join-Path $project 'contracts\python\src')
    Set-Location -LiteralPath $project

    if (-not (Test-Path -LiteralPath (Join-Path $pgData 'PG_VERSION'))) {
        if (Test-Path -LiteralPath $pgData) { throw '新版数据库目录尚未初始化完成，请检查运行目录。' }
        if (Test-Listener $dbPort) { throw "新版数据库端口 $dbPort 已被占用。" }
        Write-Host '正在初始化最新版的独立数据库。'
        $passwordFile = Join-Path $runtime 'postgres-password.tmp'
        [IO.File]::WriteAllText($passwordFile, $dbPassword + "`n", [Text.UTF8Encoding]::new($false))
        try {
            & (Join-Path $pgBin 'initdb.exe') -D $pgData -U $dbUser --encoding=UTF8 --locale=C `
                --auth=scram-sha-256 "--pwfile=$passwordFile"
            if ($LASTEXITCODE -ne 0) { throw '新版数据库初始化失败。' }
        } finally {
            Remove-Item -LiteralPath $passwordFile -Force -ErrorAction SilentlyContinue
        }
    }
    & (Join-Path $pgBin 'pg_ctl.exe') -D $pgData status *> $null
    if ($LASTEXITCODE -ne 0) {
        if (Test-Listener $dbPort) { throw "新版数据库端口 $dbPort 已被占用。" }
        & (Join-Path $pgBin 'pg_ctl.exe') -D $pgData -l (Join-Path $runtime 'postgres.log') `
            -o "-h 127.0.0.1 -p $dbPort" -w start
        if ($LASTEXITCODE -ne 0) { throw '新版数据库启动失败。' }
    }
    $dbExists = & (Join-Path $pgBin 'psql.exe') -h 127.0.0.1 -p $dbPort -U $dbUser -d postgres -tAc `
        "SELECT 1 FROM pg_database WHERE datname = '$dbName'"
    if ($LASTEXITCODE -ne 0) { throw '无法检查最新版数据库。' }
    if (-not $dbExists -or $dbExists -notmatch '^\s*1\s*$') {
        & (Join-Path $pgBin 'createdb.exe') -h 127.0.0.1 -p $dbPort -U $dbUser $dbName
        if ($LASTEXITCODE -ne 0) { throw '新版数据库创建失败。' }
    }
    & $python -m alembic -c backend/alembic.ini upgrade head
    if ($LASTEXITCODE -ne 0) { throw '数据库升级失败，请查看上方提示。' }
    $seedMarker = Join-Path $runtime 'demo-seeded.txt'
    if (-not (Test-Path -LiteralPath $seedMarker)) {
        & $python -m classroom_api.seed
        if ($LASTEXITCODE -ne 0) { throw '初始化演示账号失败，请查看上方提示。' }
        'initialized' | Set-Content -LiteralPath $seedMarker -Encoding ASCII
    }
    Write-Host '正在启动最新版平台。'
    $backend = Start-Hidden $python @('-m','uvicorn','classroom_api.main:create_app','--factory','--host','127.0.0.1','--port','8022') 'backend'
    $gateway = Start-Hidden $python @('-m','uvicorn','classroom_agent.main:create_app','--factory','--host','127.0.0.1','--port','8023') 'gateway'
    $web = Start-Hidden $node @(('"' + $vite + '"'),'frontend','--host','127.0.0.1','--port','5184') 'frontend'
    $proxy = Start-Hidden $node @(('"' + (Join-Path $runtime 'proxy.mjs') + '"')) 'proxy'
    $deadline = (Get-Date).AddSeconds(90)
    do {
        Start-Sleep -Seconds 2
        foreach ($process in $started) {
            $process.Refresh()
            if ($process.HasExited) { throw '平台服务启动失败，请检查运行目录中的日志。' }
        }
        $healthy = (Test-Healthy 'http://127.0.0.1:8022/ready') -and
            (Test-Healthy 'http://127.0.0.1:8023/health') -and (Test-Healthy $site)
    } until ($healthy -or (Get-Date) -ge $deadline)
    if (-not $healthy) { throw '平台启动超时，请检查运行目录中的日志。' }
    $savedProcesses = @($started | ForEach-Object {
        @{ id = $_.Id; started = $_.StartTime.ToUniversalTime().Ticks }
    })
    @{ processes = $savedProcesses; envHash = $envHash } | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding UTF8
    Write-Host "最新版已就绪：$site"
    if (-not $NoOpen) { Start-Process $site }
} catch {
    foreach ($process in $started) {
        if (-not $process.HasExited) { Stop-Process -Id $process.Id -ErrorAction SilentlyContinue }
    }
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor Red
    if ([Environment]::UserInteractive -and [Environment]::GetCommandLineArgs() -notcontains '-NonInteractive') { Read-Host '按回车关闭' }
    exit 1
} finally {
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
}
