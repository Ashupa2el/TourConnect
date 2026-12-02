# Put this project on GitHub (optional)

The project files are ready locally. To publish them, create a **Private** repository on GitHub first. Keep it private unless you have checked the reuse licences of all included datasets.

Then open PowerShell in the extracted project folder and run:

```powershell
git init -b main
git add .
git commit -m "Build India Tourism Explorer ML project"
git remote add origin https://github.com/YOUR-USERNAME/india-tourism-explorer.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username and use the repository URL GitHub shows you. Git may ask you to authenticate through a browser or credential manager. Do not put passwords or personal access tokens in source files.
