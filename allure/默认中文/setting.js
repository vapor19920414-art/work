let allureSettings = JSON.parse(localStorage.getItem('ALLURE_REPORT_SETTINGS')) || {};
allureSettings.language = 'zh';
localStorage.setItem('ALLURE_REPORT_SETTINGS', JSON.stringify(allureSettings));