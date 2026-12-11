# MindLens — Codex'e başlama rehberi

Bu klasör **sıfırdan uygulama geliştirmen için kaynak paketidir**, çalışır uygulama henüz değildir.

## Nasıl başlatılır?

1. `MindLens_Codex_Starter.zip` dosyasını bilgisayarında bir klasöre çıkart.
2. Çıkan **`MindLens_Codex_Starter` klasörünü** Codex'te proje / çalışma alanı olarak aç (ZIP'i tek başına yüklemek yerine açılmış klasörle çalış).
3. Aynı klasördeki **`CODEX_MASTER_PROMPT.md` dosyasının tamamını** yeni Codex sohbetine yapıştır veya Codex'e `CODEX_MASTER_PROMPT.md dosyasındaki talimatları uygula` de. En güvenilir yöntem, ilk prompt'ta bu dosyayı açıkça okutmak.
4. Codex önce `python scripts/verify_assets.py` komutuyla mevcut dosyaları kontrol etsin; ardından ilk çalışan uygulamayı geliştirsin.
5. API anahtarını kod içine veya sohbete yazma. Codex'in hazırlayacağı backend `.env` içine yerel olarak gir. Bu paketteki `.env.example` sadece örnektir ve gerçek anahtar içermez.
6. Ayrı bir Freud/Jung/Rogers ZIP'i tekrar yüklemene gerek yok. Üçü de **`assets/`** altında tam klasör hâlinde bulunuyor.

**Uyarı:** Kaynaklar geliştirme/değerlendirme için hazırlanmış ve bazıları `pending_project_review` işaretli; canlı model değerlendirmesi yapılmış değil. Codex bunları otomatik olarak klinik açıdan doğrulanmış veya yayın hakkı temizlenmiş kabul etmemeli.

## Önemli dosyalar

- `assets/mindlens-freud/` — **en güncel Freud v1.1** profil ve test sürümü (içerik corpus sürümü 1.0.0)
- `assets/mindlens-jung/` — Jung v1.0
- `assets/mindlens-rogers/` — Rogers v1.0 + çapraz perspektif testleri
- `docs/CONVERSATION_ENGINE_SPEC.md` — daha önce kararlaştırdığımız motorun davranış ve RAG kuralları
- `docs/DESIGN_DECISIONS.md` — kapsam, teknolojiler, özelliklerin sınırı
- `docs/course/` — öğretmenin 6 sayfalık proje PDF'i ve hazırlanmış proposal
- `CODEX_MASTER_PROMPT.md` — Codex için tam başlangıç talimatı

## İlk kontrol

Python kuruluysa, açılmış proje klasöründe:

```powershell
python scripts/verify_assets.py
```

Bu yalnızca paketlerin **yapısal doğrulaması**dır. API kullanımı, chatbot başarısı ve Türkçe RAG doğruluğu ancak uygulama geliştirildikten sonra ayrıca test edilebilir.
