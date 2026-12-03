const fs=require('fs'); const F=require('./build/audiology/fitting');
const P=JSON.parse(fs.readFileSync('data/profiles.json'));
fs.writeFileSync(process.argv[2],JSON.stringify(P.map(p=>({id:p.id,left:F.nalrGains(p.left),right:F.nalrGains(p.right),comp:F.compressionFor(p.left,F.nalrGains(p.left))}))));
