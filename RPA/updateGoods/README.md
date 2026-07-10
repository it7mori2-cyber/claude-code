# updateGoods: SharePoint Excel → 1515 (weekday 10:10)

Downloads the Excel file behind a SharePoint sharing link and saves it as
`1515.xlsx` under `\\192.168.7.27\share1\RPA\updateGoods\update`, on
weekdays at 10:10.

This must run on a machine inside the LAN that can reach both the internet
(SharePoint/Microsoft Graph) and `\\192.168.7.27\share1`. It cannot run from
a cloud sandbox, so this folder only contains the script and setup
instructions — you need to install/schedule it on that machine yourself.

## 1. Azure AD app registration (one-time, done by a tenant admin)

The script authenticates to Microsoft Graph unattended (client-credentials
flow), since no user is logged in when the scheduled task fires.

1. Azure Portal → Azure Active Directory → App registrations → New
   registration. Any name (e.g. `rpa-updategoods`), single tenant.
2. Note the **Application (client) ID** and **Directory (tenant) ID**.
3. API permissions → Add a permission → Microsoft Graph → **Application
   permissions** → add `Files.Read.All` (or `Sites.Read.All` if the file
   later moves to a team site). Click **Grant admin consent**.
4. Certificates & secrets → New client secret. Copy the secret **value**
   immediately (it's shown once).

## 2. Configure the script

On the machine that will run the task:

1. Copy `config.example.json` to `config.json` in this same folder and fill
   in `TenantId` and `ClientId` from step 1. `ShareUrl` and
   `DestinationDirectory` are already prefilled for this job.
2. Store the client secret in an environment variable — do **not** put it in
   `config.json` (which may end up in source control). Set a machine-level
   environment variable named `SP_UPDATEGOODS_CLIENT_SECRET` (matches
   `ClientSecretEnvVarName` in the config) with the secret value, e.g.:

   ```powershell
   [Environment]::SetEnvironmentVariable(
       'SP_UPDATEGOODS_CLIENT_SECRET', '<secret value>', 'Machine')
   ```

   Restart the machine/session afterwards so the scheduled task picks it up.

3. `config.json` is git-ignored — never commit real tenant/client IDs or
   secrets alongside this repo.

## 3. Test it manually

```powershell
cd RPA\updateGoods
.\Get-SharePointExcelTo1515.ps1
```

Check that `\\192.168.7.27\share1\RPA\updateGoods\update\1515.xlsx` was
created/updated, and review `logs\<date>.log` for details.

## 4. Schedule it (weekdays at 10:10)

Run once, as administrator, on the target machine:

```powershell
cd RPA\updateGoods
.\Register-ScheduledTask.ps1
```

You'll be prompted for the credentials of the account the task should run
as — use an account that has write access to `\\192.168.7.27\share1`
(the built-in SYSTEM account cannot reach network shares). This creates a
Task Scheduler task named `RPA-UpdateGoods-1515` triggered Mon–Fri at 10:10.

To change the time or task name, pass parameters, e.g.:

```powershell
.\Register-ScheduledTask.ps1 -StartTime '10:10' -TaskName 'RPA-UpdateGoods-1515'
```

## Files

| File | Purpose |
|---|---|
| `Get-SharePointExcelTo1515.ps1` | Main script: resolves the share link via Graph, downloads the file, saves it as `1515.<ext>`. |
| `config.example.json` | Template for `config.json` (tenant/client IDs, share URL, destination). |
| `Register-ScheduledTask.ps1` | One-time helper to create the Mon–Fri 10:10 scheduled task. |
| `logs/` | Daily run logs written by the main script. |
