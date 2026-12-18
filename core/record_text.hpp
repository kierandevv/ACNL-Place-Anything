#pragma once

namespace outdoor {
// Compact the game's UTF-16 message in place. Only the controls found
// in the record player are supported. A tab marks the title insertion
// point for the UTF-8 item name. Never forward controls to the renderer.
inline bool recordMessage(char16_t* text, unsigned size, bool female, bool needsTitle,
                          bool* highlight=nullptr) {
    unsigned read=0,write=0;
    bool title=false,accent=false;
    if (highlight) *highlight=false;
    while (read<size) {
        const auto ch=text[read++];
        if (!ch) {
            text[write]=0;
            return write && title==needsTitle;
        }
        if (ch!=14) {
            if (ch<32 && ch!=10) return false;
            text[write++]=ch;
            continue;
        }
        if (size-read<3) return false;
        const unsigned group=text[read++],kind=text[read++],bytes=text[read++];
        if (bytes%2 || bytes/2>size-read) return false;
        const unsigned end=read+bytes/2;
        if (group==17 && kind==3 && bytes==2 && !text[read] && !title) {
            title=true;
            if (highlight) *highlight=accent;
            text[write++]=9;
        } else if (group==14 && kind==6) {
            // French agreement. Both alternatives carry a byte length.
            for (unsigned option=0;option<2;++option) {
                if (read==end) return false;
                const unsigned length=text[read++];
                if (length%2 || length/2>end-read) return false;
                for (unsigned i=0;i<length/2;++i) {
                    const auto letter=text[read++];
                    if (letter<32) return false;
                    if (option==unsigned(female)) text[write++]=letter;
                }
            }
            if (read!=end) return false;
        } else if (group==0 && kind==3 && bytes==2) {
            accent=text[read]==2;
        } else return false;
        read=end;
    }
    return false;
}
}
