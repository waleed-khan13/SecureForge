const { test,expect }=require('../../tools/playwright/node_modules/playwright/test')
test('local fixture', async({page})=>{await page.setContent('<main>Private demo</main>');await expect(page.locator('main')).toHaveText('Private demo')})
