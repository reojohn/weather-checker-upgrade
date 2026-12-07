// Coordinates are approximate city centers; the same 21 cities as the legacy app.
export const cities = [
['Manila',14.5995,120.9842],['Cebu',10.3157,123.8854],['Davao',7.1907,125.4553],['Baguio',16.4023,120.5960],['Iloilo',10.7202,122.5621],['Cagayan de Oro',8.4542,124.6319],['Zamboanga City',6.9214,122.0790],['Taguig',14.5176,121.0509],['Makati',14.5547,121.0244],['Pasig',14.5764,121.0851],['Antipolo',14.6255,121.1245],['Bacolod',10.6765,122.9509],['General Santos',6.1164,125.1716],['Angeles City',15.1450,120.5887],['Lipa',13.9411,121.1631],['Caloocan',14.6500,120.9667],['Las Piñas',14.4453,120.9939],['Muntinlupa',14.4081,121.0415],['Quezon City',14.6760,121.0437],['Marikina',14.6507,121.1029],['Parañaque',14.4793,121.0198]
].map(([name,latitude,longitude])=>({name,latitude,longitude,country:'Philippines'}));

// A descriptive approximation only; do not send precise GPS to a second service.
export function nearbyLabel(lat,lon){
  const rad=x=>x*Math.PI/180;
  let nearest=null, distance=Infinity;
  for(const city of cities){const a=Math.sin(rad(city.latitude-lat)/2)**2+Math.cos(rad(lat))*Math.cos(rad(city.latitude))*Math.sin(rad(city.longitude-lon)/2)**2;const km=12742*Math.asin(Math.sqrt(Math.min(1,a)));if(km<distance){nearest=city;distance=km;}}
  return distance<=20?{name:`Near ${nearest.name}`,country:'Philippines'}:{name:'Current location',country:''};
}
