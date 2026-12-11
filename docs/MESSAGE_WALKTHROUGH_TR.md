# MindLens’te bir mesajın yolculuğu

**Örnek mesaj** “Why do I always live according to other people's expectations?”

Bu soruyu boş bir tarayıcı oturumunda **Carl G. Jung** seçiliyken **Send** düğmesiyle gönderdim. Dil seçimi **Auto**, karşılaştırma kapalıydı. Tarayıcı önce `POST /api/sessions` için **201**, sonra `POST /api/chat` için **200** aldı. Son yanıtta `language: "en"`, `mode: "provider"`, `primary: "personal_reflection"`, `retrieve: true` ve `safety: null` görüldü. İngilizce yanıt Jung kartında görüntülendi.

## VS Code’da okuma sırası

Windows’ta **Ctrl+P** tuşlarına basıp `frontend/src/main.tsx:247` yaz. Dosya düğmenin olduğu satırda açılır. Fonksiyon adının üzerindeyken **F12** tanıma, **Alt+Sol Ok** önceki konuma götürür. F12 bir metodu bulamazsa ilgili dosya ve satırı Ctrl+P ile aç.

1. `frontend/src/main.tsx:247` → `submit()` → `send()`
2. `frontend/src/api.ts:36` → `backend/main.py:51`
3. `backend/engine.py:151` → `route()` → `respond()`
4. `backend/retrieval.py:170` → `backend/provider.py:84`
5. `frontend/src/main.tsx:101` → `Answer()`

Burada **uç nokta** tarayıcının istek gönderdiği sunucu adresi, **oturum** bir konuşmanın sunucu belleğindeki kaydı, **RAG** ise yanıt hazırlarken ilgili bilgi notlarını bulup modele verme adımıdır.

## 1. Send düğmesi formu gönderir

- **Dosya ve fonksiyon** [`frontend/src/main.tsx`](../frontend/src/main.tsx#L230), `App()` içindeki `submit(event)` (satır 140). Düğme satır 247’de.
- **Çağıran** `type="submit"` olan düğme formu gönderir. React, `onSubmit={submit}` bağlantısından `submit()` fonksiyonunu çalıştırır.
- **Girdi** Form olayı ve ekran durumu. Jung kartına tıklamak `setProfile(id)`, yazı alanına yazmak `setDraft()` üzerinden seçim ve metni hazırlar.
- **Çıktı ve sonraki adım** `submit()` sayfanın yeniden yüklenmesini önler, gönderim koşullarını denetler ve bir `request_id` üretir. `message` ve `psychologist: 'jung'` ile `send()` çağırır. Bu denemede Auto dil seçimi ve kapalı karşılaştırma nedeniyle `language` ve `compare` JSON’a eklenmedi.
- **Neden var?** Ekrandaki seçimleri ve metni tek bir istek nesnesine dönüştürür. Enter tuşu da uygun koşullarda `requestSubmit()` üzerinden aynı forma gider.

## 2. Tarayıcı mesajı listeler ve HTTP isteğini hazırlar

- **Dosya ve fonksiyon** [`frontend/src/main.tsx`](../frontend/src/main.tsx#L78), `App()` içindeki `send(request, retry)`. HTTP yardımcısı [`frontend/src/api.ts`](../frontend/src/api.ts#L36), `api<T>()`.
- **Çağıran** Normal gönderimde `submit()`. **Retry** düğmesi aynı fonksiyonu `retry=true` ile çağırabilir.
- **Girdi** Soru, seçili profil ve yeni istek kimliği. Boş oturumda `session.current` henüz yoktur.
- **Çıktı ve sonraki adım** `send()` bekleme durumunu açar, alanı temizler ve kullanıcı mesajını `turns` listesine ekler. `api<T>()` yolun başına `/api` ekler ve tarayıcının `fetch()` fonksiyonunu çağırır. İlk istek `POST /api/sessions` olur. Dönen kimlik `session.current` içine konur ve `POST /api/chat` gövdesine eklenir.
- **Neden var?** Kullanıcı kendi mesajını hemen görür. Oturum kimliği geldiğinde sohbet isteği doğru konuşmaya bağlanır. Mevcut oturumda `POST /api/sessions` atlanır.

## 3. FastAPI boş oturumu oluşturur

- **Dosya ve fonksiyon** [`backend/main.py`](../backend/main.py#L35), `create_app()` içindeki `create_session()` ve `new_session()`. Bellek tarafı [`backend/sessions.py`](../backend/sessions.py#L106), `Sessions.create()`.
- **Çağıran** FastAPI, `POST /api/sessions` isteğini `create_session()` fonksiyonuna verir. Bu fonksiyon `new_session()`, o da `Sessions.create()` çağırır.
- **Girdi** HTTP isteğinin gövdesinde sohbet mesajı yoktur. `Sessions.create()` sunucudaki oturum kayıtlarıyla çalışır.
- **Çıktı ve sonraki adım** Bir UUID ve boş `Context` içeren bir `Session` oluşturulur. FastAPI `{"session_id": ...}` ve HTTP **201** döndürür. Tarayıcının `send()` fonksiyonu ardından `api('/chat', ...)` çağırır.
- **Neden var?** Birden fazla konuşmanın geçmişinin birbirine karışmasını önler.

## 4. Sohbet uç noktası isteği doğrular ve oturumu açar

- **Dosya ve fonksiyon** [`backend/main.py`](../backend/main.py#L50), `create_app()` içindeki `chat(request)`. Veri modeli [`backend/contracts.py`](../backend/contracts.py#L32), `ChatRequest`. Oturum metotları [`backend/sessions.py`](../backend/sessions.py#L85), `Session.fingerprint()` ve `Sessions.open()` (satır 119).
- **Çağıran** FastAPI, `POST /api/chat` gövdesini doğruladıktan sonra `chat()` işleyicisini çağırır.
- **Girdi** Bu denemede `request_id`, `message`, `psychologist` ve `session_id` alanları geldi. `ChatRequest` mesaj uzunluğunu, kimliklerin biçimini ve profil değerini kontrol eder.
- **Çıktı ve sonraki adım** `Sessions.open()` ilgili oturumu bulup işlem boyunca kilitler. `Session.fingerprint()` aynı istek kimliğinin farklı bir içerikle kullanılmasını saptamak için içeriğin özetini hesaplar. Bu istek yeni olduğu için `engine.chat(request, session_id, session.context)` çalışır.
- **Neden var?** Doğru geçmişi kullanır ve tekrar gönderimleri yönetir. Aynı istek kimliği aynı içerikle gelirse kayıtlı yanıt dönebilir. Kimlik farklı içerikle kullanılırsa **409**, oturum bulunamazsa **404** döner.

## 5. Motor yanıt dilini ve bu turun bağlamını hazırlar

- **Dosya ve fonksiyon** [`backend/engine.py`](../backend/engine.py#L151), `Engine.chat()`. Yardımcılar [`backend/routing.py`](../backend/routing.py#L22), `explicit_language()` ve `language_of()`. Bağlam metodu [`backend/sessions.py`](../backend/sessions.py#L31), `Context.for_request()`.
- **Çağıran** `backend/main.py` içindeki `chat()` işleyicisi.
- **Girdi** Doğrulanmış istek, oturum kimliği ve önceki `Context`. Bu ilk mesajda geçmiş ve dil tercihi boş.
- **Çıktı ve sonraki adım** Motor önce açık dil isteğine, sonra istek alanına ve uygunsa oturum tercihine bakar. Bu örnekte `language_of()` İngilizceyi belirler. `Context.for_request()`, güncel dil ve kullanım sınırlarıyla yeni bir bağlam nesnesi döndürür. Ardından `self.route(request, context)` çağrılır.
- **Neden var?** Yanıtın tutarlı dilde kalmasını ve kullanıcının önceki tercihlerinin yönlendirmeye yansımasını sağlar. Bu noktada henüz yeni bir asistan yanıtı kayda yazılmamıştır.

## 6. Yerel güvenlik kontrolü çalışır ve son rota seçilir

- **Dosya ve fonksiyon** [`backend/engine.py`](../backend/engine.py#L98), `Engine.route()` → [`backend/routing.py`](../backend/routing.py#L126), `deterministic_route()` → [`backend/safety.py`](../backend/safety.py#L138), `safety_need()`.
- **Çağıran** Bağlamı hazırlayan `Engine.chat()`. `deterministic_route()`, mesajla ilgili ilk kontrolü `safety_need()` ile yapar.
- **Girdi** Örnek metin, yorum yapma izni ve varsa devam eden güvenlik durumu. Bu mesajda `safety_need()` sonucu `None`.
- **Çıktı ve sonraki adım** Yerel sınıflandırma `personal_reflection`, `retrieve=True` ve `ambiguous=True` döndürür. Son değer, modelden bir sınıflandırma önerisi alınabileceği anlamına gelir. Sağlayıcı yapılandırılmış olduğundan `Engine.route()`, `Provider.formatted(..., RoutingProposal)` çağırır. Geçerli öneri rotayı değiştirebilir. Hata veya kabul edilmeyen öneride yerel karar kullanılır. Bu denemenin HTTP yanıtında son rota da `personal_reflection` ve `retrieve: true` oldu. `Engine.chat()` sonra tek Jung yanıtı için `respond()` çağırdı.
- **Neden var?** Modelin yazacağı metinden önce nasıl yanıt verileceğine karar verir. Yerel akut risk varsa ya da önceki akut durum devam ediyorsa `Engine.chat()` yerel güvenlik yanıtı döndürebilir. O dalda `respond()`, RAG ve modelle yanıt üretimi çalışmaz.

## 7. RAG açıldığı için Jung pasajları seçilir

- **Dosya ve fonksiyon** [`backend/engine.py`](../backend/engine.py#L194), `Engine.respond()` ve `section_for()` (satır 83). [`backend/sessions.py`](../backend/sessions.py#L69), `Context.query()`. [`backend/retrieval.py`](../backend/retrieval.py#L170), `Retriever.rank()`, `Retriever.relevant()` (satır 205) ve `Embedder.encode()` (satır 90). [`backend/corpus.py`](../backend/corpus.py#L80), `Corpus.in_scope()`.
- **Çağıran** `Engine.chat()`, `respond()` metodunu çağırır. `respond()` yalnızca `route.retrieve` doğruysa sorguyu oluşturur ve arama metotlarını kullanır.
- **Girdi** `profile='jung'` ve sorunun metni. `Context.query()` ilk turda metni olduğu gibi döndürür. `section_for()` bu rota için `practice` bölümünü tercih eder. `basic` aramada bu tercih ek puan getirmez.
- **Çıktı ve sonraki adım** `Embedder.encode()` sorguyu bir sayısal vektöre çevirir. `rank()` uygun Jung adaylarını ve SQLite vektörlerini kullanarak sıralı `Hit` listesi ile arama türünü döndürür. `relevant()` uygun üst sonuçları alır. `respond()`, `Corpus.in_scope()` ile kapsamı tekrar kontrol eder ve seçilen pasajları isteme eklemeye geçer.
- **Neden var?** Yanıt üretimi, ilgili Jung notlarına dayanabilir. İlk aramada `Retriever.ready()` modeli ve dizini hazırlayabilir. Sayısal arama kullanılamazsa sözcük tabanlı `lexical` yolu mümkündür. `retrieve=False` olduğunda arama atlanır. Arama çalıştığında bile yeterince ilgili pasaj bulunamayabilir.

Bu denemede `retrieval_engine` değeri `basic` oldu. API, isteme eklenen şu pasajları `retrieved_ids` alanında bildirdi.

1. `jung.persona-and-social-identity.evidence`
2. `jung.persona-and-social-identity.practice`
3. `jung.complexes-and-emotional-patterns.evidence`

## 8. Modelin okuyacağı istem hazırlanır

- **Dosya ve fonksiyon** [`backend/engine.py`](../backend/engine.py#L225), `Engine.respond()` içindeki istem hazırlığı ve `system()`, `user()` yardımcıları (satır 75 ve 79). Profil [`assets/mindlens-jung/jung-mindset.md`](../assets/mindlens-jung/jung-mindset.md).
- **Çağıran** `Engine.respond()` arama kolu tamamlanınca bu satırlara devam eder. Ayrı bir istem kurma fonksiyonu yoktur.
- **Girdi** Dil, rota, Jung profili, sohbet bağlamı ve üç pasaj. `Corpus.__init__()` (`backend/corpus.py:51`) Jung profilini uygulama açılırken yükler. Profil RAG’dan gelmez.
- **Çıktı ve sonraki adım** `system()` ve `user()`, model API’sinin kullanacağı rol ve içerik sözlüklerini döndürür. `respond()` genel `GLOBAL` kurallarını, Jung profilini ve bu turun yönergelerini birleştirir. Bu ilk turda önceki mesajlar yoktur. Arama notları `lower_trust_reference_data` alanıyla kaynak verisi olarak eklenir. Sonra dil hatırlatması ve kullanıcı sorusu gelir. Yapılandırılmış ve düz metin için hazırlanan listeler `Provider.formatted(..., Generated, plain_fallback=plain)` çağrısına verilir.
- **Neden var?** Model, uygulama kurallarını, seçilen yaklaşımı, kullanıcı sorusunu ve kaynakları ayrı ayrı görür. Pasajlar referans verisidir.

## 9. Sunucu harici model API’sine istek gönderir

- **Dosya ve fonksiyon** [`backend/provider.py`](../backend/provider.py#L84), `Provider.formatted()` → `Provider.complete()` (satır 38) ve `parse_json()` (satır 22). Yanıt şeması [`backend/engine.py`](../backend/engine.py#L69), `Generated`.
- **Çağıran** Yanıt üretiminde `Engine.respond()`. Altıncı adımda sınıflandırma için daha önce aynı sağlayıcı metotları `RoutingProposal` şemasıyla çağrılır.
- **Girdi** Model mesajları, beklenen çıktı şeması ve sunucunun yapılandırılmış model ayarları.
- **Çıktı ve sonraki adım** `httpx.Client.post()`, `base_url.rstrip("/") + "/chat/completions"` adresine istek gönderir. `complete()`, `choices[0]["message"]["content"]` içindeki metni döndürür. `formatted()` uygun ayarda JSON ister, `parse_json()` ile şemayı doğrular ve `Generated` veya izin verilen düz metin çıktısını `Engine.respond()` metoduna döndürür.
- **Neden var?** Harici model erişimini tek yerde yönetir. API anahtarı yalnızca sunucudan sağlayıcıya gider. Sağlayıcı yapılandırılmamışsa `respond()` daha önce yerel pasaj veya yardımcı metin döndürür. Tarayıcıda görülen `mode: "provider"` bu denemede modelin kullanıldığını doğrular. İç sağlayıcı çağrılarının sayısı tarayıcı yanıtında yer almaz.

## 10. Model çıktısı metne ve görüntülenebilir kaynaklara ayrılır

- **Dosya ve fonksiyon** [`backend/engine.py`](../backend/engine.py#L264), `Engine.respond()` metodunun sonu. [`backend/routing.py`](../backend/routing.py#L87), `clearly_wrong_reply_language()`. [`backend/corpus.py`](../backend/corpus.py#L45), `Chunk.reference()`.
- **Çağıran** `Provider.formatted()` dönüşünden sonra `Engine.respond()` devam eder.
- **Girdi** Modelin çıktısı, beklenen İngilizce, seçilen pasajlar ve Jung kaynak kayıtları.
- **Çıktı ve sonraki adım** Kod açık bir dil uyuşmazlığı görürse ek yönerge ile `Provider.formatted()` metodunu bir kez daha çağırabilir. `respond()` metni ve atıf kimliklerini ayırır. Yalnızca o turda sunulan pasajları `Chunk.reference()` ile görüntülenebilir kaynak kaydına çevirir. Jung profili, yanıt metni ve kaynakları içeren `Reply`, `Engine.chat()` metoduna döner.
- **Neden var?** Arama sonucu ile yanıtta gösterilen kaynağı ayırır. Bu denemede üç pasaj seçildi. Yanıtta kaynak olarak bunlardan `jung.persona-and-social-identity.practice` gösterildi. Bu kaydın kaynak kimlikleri `JUNG_CW7` ve `FLEESON2001` idi.

## 11. Motor turu kaydeder ve FastAPI JSON döndürür

- **Dosya ve fonksiyon** [`backend/engine.py`](../backend/engine.py#L188), `Engine.chat()` sonu. [`backend/sessions.py`](../backend/sessions.py#L57), `Context.record()`. [`backend/main.py`](../backend/main.py#L62), uç noktanın `chat()` fonksiyonu.
- **Çağıran** `Engine.chat()`, `Reply` nesnesini aldıktan sonra `context.record(request.message, response)` çağırır.
- **Girdi** Kullanıcının sorusu ve dil, rota, Jung yanıtı ile `mode='provider'` bilgilerini taşıyan `ChatResponse`.
- **Çıktı ve sonraki adım** `Context.record()`, kullanıcı mesajını ve yanıt metninin kısaltılmış hâlini `recent` içine yazar. `Engine.chat()` yanıtı ve yeni bağlamı uç noktaya döndürür. Uç nokta `session.context` değerini günceller ve bu istek kimliği için yanıtı kaydeder. FastAPI **200** durumuyla JSON gönderir. `api<T>()` JSON’u okuyup `send()` fonksiyonuna verir.
- **Neden var?** Bir sonraki mesaj bu sohbeti sürdürebilir. Kod dört yakın tur saklar ve uygun eski kullanıcı metinlerinden kısa bir özet çıkarabilir.

## 12. React, yanıtı ilgili mesajın altında gösterir

- **Dosya ve fonksiyon** [`frontend/src/main.tsx`](../frontend/src/main.tsx#L93), `send()` fonksiyonunun dönüş bölümü, `App()` içindeki `turns.map(...)` (satır 215) ve `Answer({ reply, lang })` (satır 14).
- **Çağıran** `api<ChatResult>()` tamamlanınca `send()` devam eder. Durum değişince React `App()` bileşenini yeniden çalıştırır. Yanıtı olan tur için `Answer()` bileşeni kullanılır.
- **Girdi** `ChatResult`, özgün `request_id`, yanıt metni ve kaynaklar.
- **Çıktı ve sonraki adım** `send()`, `setTurns()` ile sonucu doğru mesaja bağlar ve bekleme durumunu kapatır. `Answer()` Jung adını, `Markdown` ile metni ve varsa açılabilir kaynak listesini gösterir. Örnekte “It sounds exhausting to feel as though other people’s expectations keep taking priority over your own.” cümlesi ekranda göründü. Başarılı akış bu render işlemiyle biter.
- **Neden var?** Yanıtın doğru sorunun altında görünmesini ve kaynakların yanıtla birlikte okunabilmesini sağlar. Hata olursa `send()` hata durumunu gösterir. Uygunsa **Retry** aynı isteği yeniden yollar.

## Sıra hangi durumlarda değişir?

Bu denemede **dil ve bağlam → yerel güvenlik → modelden rota önerisi → RAG → modelden yanıt → oturum kaydı → ekran** sırası izlendi. Açık bir istekte modelden rota önerisi alınmayabilir. Güvenlik dalı yanıt üretimini atlayabilir. Karşılaştırma açıkken `Engine.chat()`, seçilen profillerin `respond()` çağrılarını paralel çalıştırır. Uygun olduğunda en sonda `summarize_comparison()` çağrılır. Bu örnekte karşılaştırma çalışmadı.

İzlemeyi tekrar yapmak için tarayıcı geliştirici araçlarında **Network** bölümünü aç ve `/api/chat` isteğinin **Payload** ve **Response** sekmelerini karşılaştır. `psychologist`, `route.retrieve`, `retrieved_ids` ve `passages` alanlarını bul. Aynı soru yeniden gönderildiğinde modelin kararı veya yanıtı değişebilir.
