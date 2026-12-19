#pragma once
#include <stdint.h>

namespace outdoor {
struct ProfileFailures {
    struct Failure { uint32_t site, expected, observed; };
    static constexpr unsigned capacity=16;
    Failure entries[capacity]{};
    unsigned count=0;
    void record(uint32_t site,uint32_t expected,uint32_t observed) {
        if (count<capacity) entries[count++]={site,expected,observed};
    }
    bool passed(bool complete) const { return complete && count==0; }
};
constexpr uint64_t eurOriginal=0x0004000000086400ULL;
constexpr uint64_t eurWelcome=0x0004000000198F00ULL;

// Coordinates in source are EUR Welcome amiibo 1.5. VapeCord's paired
// European columns agree through 0x6B09F0 and differ by 40 bytes from
// 0x6B9690 through 0x81E9B0. Check both intervening clusters independently.
struct Edition {
    unsigned audio=0,stats=0,late=0;
    uint32_t site(uint32_t a) const {
        // EUR original reads WA 0x6B40C8 at 0x6B40F0 and calls
        // 0x6B47C0 from 0x58CEFC. Keep the intervening gap unmapped.
        if ((a>=0x6B4090 && a<=0x6B4104) || a==0x6B4798) return a+late;
        // Provisional original HoldSound mapping. Validate both the call
        // displacement and the method before installing the hook.
        if (a>=0x820658 && a<=0x8208F4) return a+late;
        if (a>=0x6B9690 && a<=0x81E9B0) return a+late;
        if (a>=0x6B1FFC && a<=0x6B2048) return a+audio;
        if (a>=0x6B8478 && a<=0x6B848C) return a+stats;
        return a;
    }
    uint32_t expected(uint32_t a,uint32_t word) const {
        // Only known code pointers move. E.g. 0x727446 is the string Ftr.
        if (a==0x906028 || a==0x90602C || a==0x956404 || a==0x7F2008)
            return site(word);
        // ARM B/BL encode a signed displacement from PC+8. Unsigned
        // arithmetic here deliberately wraps negative 24-bit offsets.
        if (a<0x83A000 && (word&0x0E000000)==0x0A000000) {
            const uint32_t target=a+8+(((word&0xFFFFFF)^0x800000)-0x800000)*4;
            return (word&0xFF000000)|(((site(target)-site(a)-8)>>2)&0xFFFFFF);
        }
        return word;
    }
    template<class Match>
    bool select(uint64_t title,Match match) {
        *this=Edition{};
        if (title==eurWelcome) return true;
        if (title!=eurOriginal) return false;
        late=40;
        const bool a0=match(0x6B1FFC,0xEBF114F0) && match(0x6B202C,0x94CD20);
        const bool a1=match(0x6B2024,0xEBF114E6) && match(0x6B2054,0x94CD20);
        const bool s0=match(0x6B8478,0xE92D4070) && match(0x6B847C,0xE1A04000);
        const bool s1=match(0x6B84A0,0xE92D4070) && match(0x6B84A4,0xE1A04000);
        if (a0==a1 || s0==s1 || (a1 && !s1)) return false;
        audio=a1 ? 40 : 0;
        stats=s1 ? 40 : 0;
        return true;
    }
};

// A test ceiling limits concurrent actors, never the number of saved
// records. Missing and malformed overrides retain the initial setting.
inline unsigned testLimit(const char* data,unsigned len,unsigned initial,unsigned maximum) {
    unsigned value=0;
    while (len && (data[len-1]=='\r' || data[len-1]=='\n')) --len;
    if (!len || len>2) return initial;
    for (unsigned i=0;i<len;++i) {
        if (data[i]<'0' || data[i]>'9') return initial;
        value=value*10+unsigned(data[i]-'0');
    }
    return value && value<=maximum ? value : initial;
}
}
