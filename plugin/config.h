#define PLUG_NAME "FaustSDN"
#define PLUG_MFR "Grame"
#define PLUG_VERSION_HEX 0x00000601
#define PLUG_VERSION_STR "0.6.1"
#define PLUG_UNIQUE_ID 'FSdn'
#define PLUG_MFR_ID 'Grme'
#define PLUG_URL_STR "https://github.com/sletz/faust-sdn"
#define PLUG_EMAIL_STR ""
#define PLUG_COPYRIGHT_STR "GPL-3.0, after SDNReverb by Pemace Electro"
#define PLUG_CLASS_NAME FaustSDN
#define BUNDLE_NAME "FaustSDN"
#define BUNDLE_MFR "Grame"
#define BUNDLE_DOMAIN "fr"
// Surround and Ambisonics (4, 9, 16 or 25 channels) where the host says which channels it wants; the standalone application and
// the Audio Unit are stereo.
#if defined(APP_API) || defined(AU_API)
#define PLUG_CHANNEL_IO "1-2 2-2"
#else
#define PLUG_CHANNEL_IO "1-2 2-2 1-6 2-6 1-8 2-8 6-6 8-8 1-4 2-4 1-9 2-9 1-16 2-16 1-25 2-25"
#endif
#ifdef VST3_API
#define CUSTOM_BUSTYPE_FUNC // that of iPlug2 stops at 16 channels: see FaustSDN.cpp
#endif
#define SHARED_RESOURCES_SUBPATH "FaustSDN"
#define PLUG_LATENCY 0
#define PLUG_TYPE 0
#define PLUG_DOES_MIDI_IN 0
#define PLUG_DOES_MIDI_OUT 0
#define PLUG_DOES_MPE 0
#define PLUG_DOES_STATE_CHUNKS 1
#define PLUG_HAS_UI 1
#define PLUG_WIDTH 1040
#define PLUG_HEIGHT 644
#define PLUG_FPS 30
#define PLUG_SHARED_RESOURCES 0
#define PLUG_HOST_RESIZE 0
#define AUV2_ENTRY FaustSDN_Entry
#define AUV2_ENTRY_STR "FaustSDN_Entry"
#define AUV2_FACTORY FaustSDN_Factory
#define AUV2_VIEW_CLASS FaustSDN_View
#define AUV2_VIEW_CLASS_STR "FaustSDN_View"
#define AAX_TYPE_IDS 'FSD1', 'FSD2'
#define AAX_PLUG_MFR_STR "Grame"
#define AAX_PLUG_NAME_STR "FaustSDN\nFSdn"
#define AAX_DOES_AUDIOSUITE 0
#define AAX_PLUG_CATEGORY_STR "Effect"
#define VST3_SUBCATEGORY "Fx|Reverb"
#define CLAP_MANUAL_URL "https://github.com/sletz/faust-sdn"
#define CLAP_SUPPORT_URL "https://github.com/sletz/faust-sdn/issues"
#define CLAP_DESCRIPTION "Reverb computed from a room by a scattering delay network, in Faust"
#define CLAP_FEATURES "audio-effect", "reverb"
#define APP_NUM_CHANNELS 2
#define APP_N_VECTOR_WAIT 0
#define APP_MULT 1
#define APP_COPY_AUV3 0
#define APP_SIGNAL_VECTOR_SIZE 64
#define ROBOTO_FN "Roboto-Regular.ttf"
