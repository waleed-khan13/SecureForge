const { test,expect }=require(require('node:path').join(process.env.SF_TEST_RUNNER,'test'))
test('local fixture', async({page})=>{await page.setContent('<main>Private demo</main>');await expect(page.locator('main')).toHaveText('Private demo')})
