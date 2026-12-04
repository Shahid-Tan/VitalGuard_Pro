package com.vitalguard.pro;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.speech.tts.Voice;
import android.webkit.*;
import android.view.*;
import android.widget.*;
import org.json.*;
import java.util.*;
import java.io.*;

public class MainActivity extends Activity {
 private WebView web;
 private SpeechRecognizer recognizer;
 private TextToSpeech tts;
 private boolean ttsReady=false;
 private static long lastRendererRecovery=0;
 private int pendingSpeech=-1, currentSpeech=-1;
 private String pendingFileName;
 private byte[] pendingFile;
 private static final String LOCAL="https://appassets.androidplatform.net/index.html";
 private static final String HOSTED="https://vitalguard.wasmer.app/?edition=8.4.0";
 @Override public void onCreate(Bundle saved){
  super.onCreate(saved);
  LinearLayout root=new LinearLayout(this); root.setOrientation(LinearLayout.VERTICAL); root.setBackgroundColor(0xff171126);
  root.setOnApplyWindowInsetsListener((v,insets)->{v.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom());return insets.consumeSystemWindowInsets();});
  LinearLayout bar=new LinearLayout(this); bar.setGravity(Gravity.CENTER_VERTICAL); bar.setPadding(12,4,12,4);
  TextView title=new TextView(this);title.setText("VitalGuard Pro");title.setTextColor(0xffe9dcff);title.setTextSize(16);bar.addView(title,new LinearLayout.LayoutParams(0,-2,1));
  Button options=new Button(this);options.setText("Menu");bar.addView(options);options.setOnClickListener(v->{PopupMenu m=new PopupMenu(this,options);m.getMenu().add("Offline ICU simulation");m.getMenu().add("Open hosted website (latest)");m.getMenu().add("External test telemetry");m.getMenu().add("ECG bench gateway (hosted)");m.getMenu().add("About & privacy");m.setOnMenuItemClickListener(item->{String label=item.getTitle().toString();if(label.startsWith("Offline")){showOffline();}else if(label.startsWith("Open")){openHosted(HOSTED);}else if(label.startsWith("ECG")){openHosted("https://vitalguard.wasmer.app/bench-gateway");}else if(label.startsWith("External")){openHosted("https://vitalguard.wasmer.app/telemetry");}else{new android.app.AlertDialog.Builder(this).setTitle("About & privacy").setMessage("Educational ICU simulation only. No real patient data. The microphone is used only during voice chat; Android's speech provider may process audio online. The offline simulator saves synthetic records on this device. The hosted edition supports optional archive synchronization. Never enter real patient details or passwords.").setPositiveButton("OK",null).show();}return true;});m.show();});
  root.addView(bar);web=new WebView(this);root.addView(web,new LinearLayout.LayoutParams(-1,0,1));setContentView(root);root.requestApplyInsets();
  WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);s.setMediaPlaybackRequiresUserGesture(false);
  web.setWebViewClient(new WebViewClient(){
   @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest req){
    if(LOCAL.equals(req.getUrl().toString())){try{return new WebResourceResponse("text/html","UTF-8",getAssets().open("index.html"));}catch(IOException e){return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream("Missing local asset".getBytes()));}}
    return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));
   }
   @Override public boolean onRenderProcessGone(WebView v,RenderProcessGoneDetail detail){
    stopRecognition();if(tts!=null)tts.stop();
    if(v.getParent() instanceof ViewGroup)((ViewGroup)v.getParent()).removeView(v);
    v.destroy();web=null;
    long now=android.os.SystemClock.elapsedRealtime();
    if(lastRendererRecovery==0||now-lastRendererRecovery>60000){lastRendererRecovery=now;recreate();}
    else{new android.app.AlertDialog.Builder(MainActivity.this).setTitle("Offline simulator interrupted").setMessage("Reopen VitalGuard to retry. Last saved fictional records are retained where storage was available.").setPositiveButton("Close",(d,w)->finish()).setCancelable(false).show();}
    return true;
   }
   @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){Uri u=r.getUrl();return !("https".equals(u.getScheme())&&"appassets.androidplatform.net".equals(u.getHost())&&"/index.html".equals(u.getPath()));}
  });
  web.addJavascriptInterface(new Bridge(),"VitalNative");
  tts=new TextToSpeech(this,status->{ttsReady=status==TextToSpeech.SUCCESS;if(ttsReady){tts.setLanguage(Locale.forLanguageTag("en-IN"));tts.setOnUtteranceProgressListener(new UtteranceProgressListener(){public void onStart(String id){send("tts",id,"start","");}public void onDone(String id){send("tts",id,"end","");}public void onError(String id){send("tts",id,"error","");}});js("window.VitalVoicesChanged&&window.VitalVoicesChanged()");}});
  showOffline();
 }
 private void openHosted(String url){stopRecognition();if(tts!=null)tts.stop();try{Intent intent=new Intent(Intent.ACTION_VIEW,Uri.parse(url));intent.addCategory(Intent.CATEGORY_BROWSABLE);startActivity(intent);}catch(android.content.ActivityNotFoundException e){new android.app.AlertDialog.Builder(this).setTitle("Open hosted website").setMessage("Open this address in a web browser: "+url).setPositiveButton("OK",null).show();}}
 private void showOffline(){stopRecognition();if(tts!=null)tts.stop();if(web!=null)web.loadUrl(LOCAL);}
 private void js(String code){runOnUiThread(()->{if(web!=null)web.evaluateJavascript(code,null);});}
 private void send(String type,String id,String event,String payload){js("window.VitalNativeEvent&&window.VitalNativeEvent("+JSONObject.quote(type)+","+JSONObject.quote(id)+","+JSONObject.quote(event)+","+JSONObject.quote(payload)+")");}
 private void stopRecognition(){currentSpeech=-1;pendingSpeech=-1;if(recognizer!=null){recognizer.cancel();recognizer.destroy();recognizer=null;}}
 private void startSpeech(int id){stopRecognition();if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)!=PackageManager.PERMISSION_GRANTED){pendingSpeech=id;requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},101);return;}if(!SpeechRecognizer.isRecognitionAvailable(this)){send("speech",""+id,"error","Speech service unavailable");return;}currentSpeech=id;recognizer=SpeechRecognizer.createSpeechRecognizer(this);recognizer.setRecognitionListener(new RecognitionListener(){
  private boolean live(){return currentSpeech==id;}
  public void onReadyForSpeech(Bundle b){if(live())send("speech",""+id,"start","");}public void onBeginningOfSpeech(){} public void onRmsChanged(float f){}public void onBufferReceived(byte[] b){}public void onEndOfSpeech(){} public void onPartialResults(Bundle b){}public void onEvent(int a,Bundle b){}
  public void onError(int e){if(live()){currentSpeech=-1;send("speech",""+id,"error",e==SpeechRecognizer.ERROR_NO_MATCH?"No speech detected":"Recognition unavailable ("+e+")");}}
  public void onResults(Bundle b){if(!live())return;currentSpeech=-1;ArrayList<String> a=b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);if(a!=null&&!a.isEmpty())send("speech",""+id,"result",a.get(0));else send("speech",""+id,"error","No speech detected");}
 });Intent intent=new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE,"en-IN");intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS,1);try{recognizer.startListening(intent);}catch(Exception e){stopRecognition();send("speech",""+id,"error","Cannot start microphone");}}
 @Override public void onRequestPermissionsResult(int r,String[] p,int[] g){super.onRequestPermissionsResult(r,p,g);if(r==101&&pendingSpeech!=-1){int id=pendingSpeech;pendingSpeech=-1;if(g.length>0&&g[0]==PackageManager.PERMISSION_GRANTED)startSpeech(id);else send("speech",""+id,"error","Microphone permission denied");}}
 private class Bridge {
  @JavascriptInterface public void listen(int id){runOnUiThread(()->startSpeech(id));}
  @JavascriptInterface public void abort(){runOnUiThread(()->stopRecognition());}
  @JavascriptInterface public String voices(){JSONArray a=new JSONArray();try{if(ttsReady&&tts.getVoices()!=null)for(Voice v:tts.getVoices()){if(!v.getLocale().getLanguage().equals("en"))continue;JSONObject o=new JSONObject();o.put("name",v.getName());o.put("lang",v.getLocale().toLanguageTag());o.put("voiceURI",v.getName());a.put(o);}}catch(Exception e){}return a.toString();}
  @JavascriptInterface public void speak(String text,String voice,float rate,float pitch,float volume,String id){runOnUiThread(()->{if(!ttsReady){send("tts",id,"error","");return;}try{tts.setLanguage(Locale.forLanguageTag("en-IN"));if(tts.getVoices()!=null)for(Voice v:tts.getVoices())if(v.getName().equals(voice)){tts.setVoice(v);break;}tts.setSpeechRate(Math.max(.5f,Math.min(1.5f,rate)));tts.setPitch(Math.max(.5f,Math.min(1.5f,pitch)));Bundle b=new Bundle();b.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME,Math.max(0,Math.min(1,volume)));if(tts.speak(text.substring(0,Math.min(2400,text.length())),TextToSpeech.QUEUE_FLUSH,b,id)==TextToSpeech.ERROR)send("tts",id,"error","");}catch(Exception e){send("tts",id,"error","");}});}
  @JavascriptInterface public void stop(){runOnUiThread(()->{if(tts!=null)tts.stop();});}
  @JavascriptInterface public void saveCsv(String name,String data){runOnUiThread(()->{try{if(data.length()>4000000)return;pendingFile=android.util.Base64.decode(data,android.util.Base64.DEFAULT);pendingFileName=name.replaceAll("[^a-zA-Z0-9._-]","_");Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.setType("text/csv");i.addCategory(Intent.CATEGORY_OPENABLE);i.putExtra(Intent.EXTRA_TITLE,pendingFileName);startActivityForResult(i,102);}catch(Exception e){Toast.makeText(MainActivity.this,"Export unavailable",Toast.LENGTH_SHORT).show();}});}
 }
 @Override protected void onActivityResult(int r,int c,Intent d){super.onActivityResult(r,c,d);if(r==102){if(c==RESULT_OK&&d!=null&&pendingFile!=null){try(OutputStream out=getContentResolver().openOutputStream(d.getData())){out.write(pendingFile);Toast.makeText(this,"Report saved",Toast.LENGTH_SHORT).show();}catch(Exception e){Toast.makeText(this,"Could not save report",Toast.LENGTH_SHORT).show();}}pendingFile=null;}}
 @Override protected void onPause(){super.onPause();stopRecognition();if(tts!=null)tts.stop();js("document.getElementById('voiceStop')?.click()");if(web!=null)web.onPause();}
 @Override protected void onResume(){super.onResume();if(web!=null)web.onResume();}
 @Override protected void onDestroy(){stopRecognition();if(tts!=null)tts.shutdown();if(web!=null){web.destroy();web=null;}super.onDestroy();}
}
