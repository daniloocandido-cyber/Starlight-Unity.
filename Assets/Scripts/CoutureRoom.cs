using UnityEngine;
using System.Collections.Generic;

namespace StarlightUnity
{
    // Original boutique accents and textiles. No files sourced from Hollywood Merge.
    public static class CoutureRoom
    {
        static Material Mat(Color color,float metal=0,float smooth=.35f)
        {
            var sh=Shader.Find("Standard");if(sh==null)sh=Shader.Find("Universal Render Pipeline/Lit");
            if(sh==null)sh=Shader.Find("Unlit/Color");
            var m=new Material(sh);m.color=color;
            if(m.HasProperty("_Metallic"))m.SetFloat("_Metallic",metal);
            if(m.HasProperty("_Glossiness"))m.SetFloat("_Glossiness",smooth);
            if(m.HasProperty("_Smoothness"))m.SetFloat("_Smoothness",smooth);
            return m;
        }
        static GameObject Shape(Transform root,string n,PrimitiveType primitive,Vector3 pos,Vector3 size,Material m)
        {
            var o=GameObject.CreatePrimitive(primitive);o.name=n;o.transform.SetParent(root,false);o.transform.localPosition=pos;o.transform.localScale=size;
            var r=o.GetComponent<Renderer>();r.sharedMaterial=m;var c=o.GetComponent<Collider>();if(c!=null)Object.Destroy(c);return o;
        }
        static void Rod(Transform root,string name,Vector3 a,Vector3 b,float width,Material m)
        {
            var d=b-a;var o=Shape(root,name,PrimitiveType.Cylinder,(a+b)*.5f,new Vector3(width,d.magnitude*.5f,width),m);
            o.transform.localRotation=Quaternion.FromToRotation(Vector3.up,d.normalized);
        }
        static void Surface(Transform root,string name,Vector3 position,Vector3 scale,Material m,Vector3[] vertices,int[] triangles,Vector2[] uv=null)
        {
            var o=new GameObject(name,typeof(MeshFilter),typeof(MeshRenderer));o.transform.SetParent(root,false);o.transform.localPosition=position;o.transform.localScale=scale;
            var mesh=new Mesh();mesh.vertices=vertices;mesh.triangles=triangles;if(uv!=null)mesh.uv=uv;mesh.RecalculateNormals();mesh.RecalculateBounds();
            o.GetComponent<MeshFilter>().sharedMesh=mesh;o.GetComponent<MeshRenderer>().sharedMaterial=m;
        }
        static Texture2D Wood()
        {
            const int n=256;var t=new Texture2D(n,n,TextureFormat.RGB24,true);var data=new Color[n*n];
            for(int y=0;y<n;y++)for(int x=0;x<n;x++){
                int plank=x/32;float u=x/256f,v=y/256f;
                float wave=Mathf.PerlinNoise(u*16,v*2)*3+Mathf.Sin(x*.63f+Mathf.PerlinNoise(u*4,v*6)*6);
                float f=.47f+.10f*wave+.04f*Mathf.Sin(plank*2.3f);
                if(x%32<2 || (y+plank*19)%128<2)f*=.56f;
                data[y*n+x]=Color.Lerp(new Color(.19f,.095f,.06f),new Color(.76f,.52f,.34f),Mathf.Clamp01(f));
            }t.SetPixels(data);t.Apply(true,true);t.wrapMode=TextureWrapMode.Repeat;t.anisoLevel=4;return t;
        }
        static Texture2D Fabric()
        {
            const int n=128;var t=new Texture2D(n,n,TextureFormat.RGB24,true);var px=new Color[n*n];
            for(int y=0;y<n;y++)for(int x=0;x<n;x++){
                float f=.80f+.12f*Mathf.PerlinNoise(x*.23f,y*.23f)+.035f*Mathf.Sin(x*2.8f)*Mathf.Sin(y*2.8f);
                px[y*n+x]=new Color(f,f,f);
            }t.SetPixels(px);t.Apply(true,true);t.wrapMode=TextureWrapMode.Repeat;return t;
        }
        static void Dress(Transform root,Vector3 pos,Material m,Material trim)
        {
            const int n=32,rows=20;var vs=new Vector3[(rows+1)*(n+1)];var uv=new Vector2[vs.Length];var ts=new int[rows*n*6];
            for(int y=0;y<=rows;y++)for(int x=0;x<=n;x++){
                float h=y/(float)rows,a=x/(float)n*Mathf.PI*2;
                float width=h<.60f?Mathf.Lerp(.29f,.095f,h/.60f):Mathf.Lerp(.095f,.15f,(h-.6f)/.40f);
                float pleat=(.013f+.03f*(1-h))*Mathf.Sin(a*11);
                int i=y*(n+1)+x;vs[i]=new Vector3(Mathf.Cos(a)*(width+pleat),h*1.12f,Mathf.Sin(a)*(width*.53f+pleat*.55f));uv[i]=new Vector2(x/(float)n,h);
                if(y<rows&&x<n){int j=(y*n+x)*6;ts[j]=i;ts[j+1]=i+n+1;ts[j+2]=i+1;ts[j+3]=i+1;ts[j+4]=i+n+1;ts[j+5]=i+n+2;}
            }
            Surface(root,"Pleated couture dress",pos,Vector3.one,m,vs,ts,uv);
            Rod(root,"Dress waist piping",pos+new Vector3(-.094f,.67f,-.055f),pos+new Vector3(.094f,.67f,-.055f),.018f,trim);
            for(int side=-1;side<=1;side+=2)Rod(root,"Dress strap",pos+new Vector3(side*.10f,1.05f,-.056f),pos+new Vector3(side*.13f,1.21f,-.028f),.019f,m);
        }
        public static void Decorate(Transform root)
        {
            var walnut=Mat(Color.white,.03f,.48f);walnut.mainTexture=Wood();walnut.mainTextureScale=new Vector2(3,3);
            var brass=Mat(new Color(.85f,.60f,.30f),.35f,.72f);
            var cream=Mat(new Color(.92f,.83f,.70f),0,.37f);
            var rose=Mat(new Color(.71f,.34f,.37f),0,.48f);rose.mainTexture=Fabric();
            var green=Mat(new Color(.18f,.39f,.31f),0,.36f);
            var dark=Mat(new Color(.24f,.11f,.12f),0,.5f);
            var silk=Mat(new Color(.80f,.59f,.35f),.05f,.66f);silk.mainTexture=rose.mainTexture;
            var teal=Mat(new Color(.21f,.42f,.42f),.05f,.47f);teal.mainTexture=rose.mainTexture;
            var floor=root.Find("Walnut parquet");if(floor!=null)floor.GetComponent<Renderer>().sharedMaterial=walnut;
            var rug=root.Find("Soft circular rug");if(rug!=null){var rm=Mat(new Color(.82f,.70f,.57f));rm.mainTexture=rose.mainTexture;rm.mainTextureScale=new Vector2(8,8);rug.GetComponent<Renderer>().sharedMaterial=rm;}
            // Rounded seating, real upholstered cushion volumes, botanical foliage and fabric folds.
            for(int side=-1;side<=1;side+=2){
                float x=side*1.53f;
                Shape(root,"Velvet stool base",PrimitiveType.Cylinder,new Vector3(x,.26f,1.65f),new Vector3(.66f,.24f,.66f),rose);
                Shape(root,"Padded seat",PrimitiveType.Sphere,new Vector3(x,.54f,1.65f),new Vector3(.68f,.22f,.68f),rose);
                Shape(root,"Stool brass band",PrimitiveType.Cylinder,new Vector3(x,.13f,1.65f),new Vector3(.68f,.035f,.68f),brass);
                for(int i=0;i<10;i++){float a=i*Mathf.PI*2/10;Shape(root,"Upholstery tuft",PrimitiveType.Sphere,new Vector3(x+.29f*Mathf.Cos(a),.36f,1.65f+.29f*Mathf.Sin(a)),Vector3.one*.045f,rose);}
                var pot=Shape(root,"Ceramic planter",PrimitiveType.Cylinder,new Vector3(side*1.8f,.31f,3.0f),new Vector3(.43f,.29f,.43f),cream);
                Shape(root,"Soil",PrimitiveType.Cylinder,new Vector3(side*1.8f,.59f,3.0f),new Vector3(.40f,.025f,.40f),dark);
                for(int i=0;i<8;i++){
                    float a=i*2.39996f;var start=new Vector3(side*1.8f,.60f,3f);var end=start+new Vector3(.30f*Mathf.Cos(a),.45f+.12f*(i%4),.30f*Mathf.Sin(a));
                    Rod(root,"Botanical stem",start,end,.025f,green);
                    var leaf=Shape(root,"Sculpted leaf",PrimitiveType.Sphere,end,new Vector3(.24f,.46f,.045f),green);
                    leaf.transform.localRotation=Quaternion.Euler(25,Mathf.Rad2Deg*a,side*35);
                }
                float rx=side*2.0f;
                Rod(root,"Garment rail",new Vector3(rx-.42f,2.45f,3.1f),new Vector3(rx+.42f,2.45f,3.1f),.036f,brass);
                Rod(root,"Garment rail support",new Vector3(rx-.42f,.08f,3.1f),new Vector3(rx-.42f,2.45f,3.1f),.035f,brass);
                for(int i=0;i<2;i++)Dress(root,new Vector3(rx-.20f+i*.38f,1.05f,3.08f),i==0?silk:teal,brass);
            }
            // Wall panels and warm lights frame the character instead of a dark geometric backdrop.
            for(int side=-1;side<=1;side+=2){
                float x=side*1.76f;Shape(root,"Inset ivory wall panel",PrimitiveType.Cube,new Vector3(x,2.62f,4.36f),new Vector3(.83f,2.45f,.055f),cream);
                Shape(root,"Sconce arm",PrimitiveType.Cylinder,new Vector3(x,2.62f,4.11f),new Vector3(.04f,.17f,.04f),brass);
                Shape(root,"Opal globe",PrimitiveType.Sphere,new Vector3(x,2.91f,4.04f),Vector3.one*.32f,cream);
            }
        }
    }
}
