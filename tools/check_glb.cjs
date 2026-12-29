// Install the optional Khronos validator in target/validation, never in assets.
const fs = require('node:fs');
const path = require('node:path');
const validator = require('../target/validation/node_modules/gltf-validator');
const root = path.join(__dirname, '..');
const files = [
    ...fs.readdirSync(path.join(root, 'assemblies/parts')).filter(f=>f.endsWith('.glb')).map(f=>'assemblies/parts/'+f),'assets/car.glb', 'assets/ej20.glb',
    ...fs.readdirSync(path.join(root, 'assemblies')).filter(f=>f.endsWith('.glb')).map(f=>'assemblies/'+f)];
(async () => {
    for (const file of files) {
        const bytes = fs.readFileSync(path.join(root,file));
        const report = await validator.validateBytes(new Uint8Array(bytes), {uri:file,maxIssues:5000});
        const issues = report.issues;
        console.log(file, report.info.totalTriangleCount,'triangles,',issues.numErrors,'errors,',issues.numWarnings,'warnings');
        const codes = new Set();
        for (const m of issues.messages) {
            if (m.severity<2 && !codes.has(m.code)) {
                console.log(m.code,m.message,m.pointer);
                codes.add(m.code);
            }
        }
        if (issues.numErrors || issues.truncated) process.exitCode = 1;
    }
})().catch(err=>{console.error(err); process.exitCode=1;});
