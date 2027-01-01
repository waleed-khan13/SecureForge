const {chromium}=require('../tools/playwright/node_modules/playwright')
;(async()=>{
 const browser=await chromium.launch(process.env.SF_BROWSER ? {executablePath:process.env.SF_BROWSER} : {channel:'msedge',headless:true})
 try{
 const page=await browser.newPage({javaScriptEnabled:false,offline:true,serviceWorkers:'block'})
 await page.route('**/*',route=>route.abort())
 await page.setContent(require('fs').readFileSync(process.argv[2],'utf8'),{waitUntil:'domcontentloaded'})
 const issues=[]
 if(!(await page.title()).trim())issues.push('missing-title')
 if(!(await page.locator('html').getAttribute('lang')))issues.push('missing-language')
 console.log(JSON.stringify(issues))
 }finally{await browser.close()}
})().catch(()=>{process.exitCode=2})
