export type Language = 'en' | 'tr'
export type Profile = 'freud' | 'jung' | 'rogers'

export const profiles: Profile[] = ['freud', 'jung', 'rogers']
export const names = { freud: 'Sigmund Freud', jung: 'Carl G. Jung', rogers: 'Carl Rogers' }

export const copy = {
  en: {
    title: 'See the same experience differently.',
    intro: 'Explore an everyday situation, look up a psychology concept, or compare how two perspectives read the same story.',
    lenses: 'Choose a perspective',
    descriptors: { freud: 'Inner conflict and recurring patterns', jung: 'Social roles, symbols, and identity', rogers: 'Lived experience, values, and choice' },
    examples: {
      freud: ['What are defense mechanisms?', 'Why do two things I want pull me in different directions?'],
      jung: ['What does Jung mean by persona?', 'Everyone expects me to be the calm one at work.'],
      rogers: ['What are conditions of worth?', 'How can I tell what I want from what others expect?'],
    },
    compare: 'Compare perspectives', stopCompare: 'Back to one perspective', selectCompare: 'Choose two or three perspectives',
    lastScenario: 'Use last message', comparison: 'Where the perspectives meet',
    clear: 'Clear chat', retry: 'Retry', send: 'Send', message: 'Your message', placeholder: 'Ask a question or describe a situation…',
    comparePlaceholder: 'Describe a situation to compare…', loading: 'Preparing a reply…', sources: 'Explore the sources',
    language: 'Reply language', auto: 'Auto', safety: 'MindLens · Safety', offline: 'Local source lookup', online: 'AI chat',
    unavailable: 'Server unavailable', offlineHelp: 'Set up a provider in the server’s .env file to enable AI chat.',
    networkError: 'Could not reach MindLens. Check that the backend is running, then retry.',
    expired: 'This chat expired. Clear the chat to start a new session.',
    localExcerpt: 'Original English note', retrievalUnavailable: 'No sufficiently relevant reference was found.',
    disclosure: 'For psychology education. MindLens does not provide therapy or diagnosis.',
    privacy: 'AI mode sends your message and relevant chat context to the configured provider.',
    localPrivacy: 'Source lookup runs locally. This review build uses materials pending project review.',
    section: { theory: 'Theory', evidence: 'Evidence', practice: 'Practice' },
  },
  tr: {
    title: 'Aynı deneyime farklı açılardan bak.',
    intro: 'Gündelik bir durumu ele al, bir psikoloji kavramını araştır veya iki bakış açısının aynı durumu nasıl ele aldığını karşılaştır.',
    lenses: 'Bir bakış açısı seç',
    descriptors: { freud: 'İçsel çatışma ve tekrar eden örüntüler', jung: 'Toplumsal roller, simgeler ve kimlik', rogers: 'Yaşantı, değerler ve kişisel seçim' },
    examples: {
      freud: ['Savunma mekanizmaları nedir?', 'İstediğim iki şey neden beni farklı yönlere çekiyor?'],
      jung: ['Jung’da persona ne demek?', 'İş yerinde herkes sakin kalan kişinin ben olmasını bekliyor.'],
      rogers: ['Değer koşulları nedir?', 'Kendi isteklerimi başkalarının beklentilerinden nasıl ayırabilirim?'],
    },
    compare: 'Bakış açılarını karşılaştır', stopCompare: 'Tek bakış açısına dön', selectCompare: 'İki veya üç bakış açısı seç',
    lastScenario: 'Son mesajı kullan', comparison: 'Bakış açılarının kesiştiği yer',
    clear: 'Sohbeti temizle', retry: 'Yeniden dene', send: 'Gönder', message: 'Mesajın', placeholder: 'Bir soru sor veya bir durumu anlat…',
    comparePlaceholder: 'Karşılaştırılacak durumu anlat…', loading: 'Yanıt hazırlanıyor…', sources: 'Kaynakları incele',
    language: 'Yanıt dili', auto: 'Otomatik', safety: 'MindLens · Güvenlik', offline: 'Yerel kaynak araması', online: 'Yapay zekâ sohbeti',
    unavailable: 'Sunucuya ulaşılamıyor', offlineHelp: 'Yapay zekâ sohbeti için sunucunun .env dosyasında bir model yapılandır.',
    networkError: 'MindLens’e ulaşılamadı. Sunucunun çalıştığını kontrol edip tekrar dene.',
    expired: 'Bu sohbetin süresi doldu. Yeni bir oturum açmak için sohbeti temizle.',
    localExcerpt: 'Özgün İngilizce not', retrievalUnavailable: 'Yeterince ilgili bir kaynak bulunamadı.',
    disclosure: 'Psikoloji eğitimi içindir. MindLens terapi sunmaz veya tanı koymaz.',
    privacy: 'Yapay zekâ modunda mesajın ve ilgili sohbet bağlamı yapılandırılan sağlayıcıya gönderilir.',
    localPrivacy: 'Kaynak araması yerelde çalışır. Bu inceleme sürümünün materyalleri proje onayı bekliyor.',
    section: { theory: 'Kuram', evidence: 'Kanıt', practice: 'Uygulama' },
  },
}
