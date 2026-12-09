import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const windows = process.platform === 'win32';
const script = fileURLToPath(new URL(windows ? './start-civicwatch.ps1' : './start-civicwatch.sh', import.meta.url));
const child = spawn(windows ? 'powershell' : 'bash', [
  ...(windows ? ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File'] : []),
  script,
  ...process.argv.slice(2)
], { stdio: 'inherit' });
child.on('error', (error) => {
  console.error(error.message);
  process.exitCode = 1;
});
child.on('exit', (code) => { process.exitCode = code ?? 1; });
