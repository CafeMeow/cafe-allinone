#!/usr/bin/env node
process.env.WORKBENCH_PRODUCT = process.env.WORKBENCH_PRODUCT || 'research'
await import('./cafe-ppt-workbench.mjs')
