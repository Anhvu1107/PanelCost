import { spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
const local = process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python'
const result = spawnSync(existsSync(local) ? local : 'python', ['../scripts/browser.py'], {
  stdio: 'inherit',
  env: { ...process.env, PYTHONUTF8: '1' },
})
if (result.error) throw result.error
process.exitCode = result.status ?? 1
