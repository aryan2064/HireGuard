export default {
  output:'standalone',
  poweredByHeader:false,
  async rewrites(){
    if(process.env.HIREGUARD_DOCKER_PROXY!=='1')return [];
    // Keep the upstream fixed and restrict browser access to the local app.
    return ['localhost','127[.]0[.]0[.]1'].map(value=>({
      source:'/api/:path*',
      has:[{type:'host',value}],
      destination:'http://backend:8000/api/:path*'
    }));
  },
  async headers(){
    return [{source:'/:path*',headers:[
      {key:'Referrer-Policy',value:'no-referrer'},
      {key:'X-Content-Type-Options',value:'nosniff'},
      {key:'X-Frame-Options',value:'DENY'}
    ]}];
  }
};
