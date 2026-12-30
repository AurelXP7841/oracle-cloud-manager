<img src="assets/icon.png" width="72" alt="">

# Oracle Cloud Manager (unofficial)

Free, open source Windows app to create and manage Oracle Cloud instances, with automatic Ampere A1 capacity search.
Available in English, French, Spanish and German. Independent project, not affiliated with Oracle.

## Install
Download `OracleCloudManager.exe` from **Releases** and run it.
The executable is not code-signed, so Windows SmartScreen may show a warning. It is built from this source by GitHub Actions. Requires WebView2 (included in Windows 11).

## Features
- Create instances with automatic network and public IP
- Continuous search across every location, at least 60 seconds between attempts
- Start, stop, restart and delete instances
- Create, view and export SSH keys

## Getting started
Open **Account**: the app creates the API key, you paste its public part into the Oracle console, then paste the configuration preview back.

## Security
- Credentials and keys are stored in `%APPDATA%\OracleCloudManager`, encrypted by Windows (DPAPI), and only sent to Oracle.
- An exported private key is not encrypted. Never share or publish it.

## Limits
- The app blocks creations above 2 OCPU / 12 GB Ampere, 2 AMD micro or 200 GB of disk. It only counts the root compartment.
- Oracle may change its free tier. There is no guarantee of getting an instance or of never being billed.
- Use at your own risk and in line with Oracle's terms.

## License
MIT
