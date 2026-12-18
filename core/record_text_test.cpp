#include "record_text.hpp"
#include <cassert>
#include <string>
using outdoor::recordMessage;

int main() {
    char16_t simple[]=u"One\nTwo";
    assert(recordMessage(simple,8,false,false) && std::u16string(simple)==u"One\nTwo");
    char16_t tagged[]={14,0,3,2,2,14,17,3,2,0,14,0,3,2,65535,'?',0};
    bool accent=false;
    assert(recordMessage(tagged,17,false,true,&accent) && accent && std::u16string(tagged)==u"\t?");
    char16_t plain[]={14,17,3,2,0,0};
    assert(recordMessage(plain,6,false,true,&accent) && !accent);
    for (bool female : {false,true}) {
        char16_t text[]={14,14,6,10,2,'a',4,'b','c',0};
        assert(recordMessage(text,10,female,false));
        assert(std::u16string(text)==(female ? u"bc" : u"a"));
    }
    for (unsigned n=0;n<10;++n) {
        char16_t text[]={14,14,6,10,2,'a',4,'b','c',0};
        assert(!recordMessage(text,n,true,false));
    }
    char16_t odd[]={14,0,3,1,0,0},bad[]={14,14,6,4,8,'a',0};
    char16_t repeat[]={14,17,3,2,0,14,17,3,2,0,0};
    char16_t unsupported[]={14,11,3,2,0,0},escape[]={27,'x',0};
    assert(!recordMessage(odd,6,false,false));
    assert(!recordMessage(bad,7,false,false));
    assert(!recordMessage(repeat,11,false,true));
    assert(!recordMessage(unsupported,6,false,false));
    assert(!recordMessage(escape,3,false,false));
    assert(!recordMessage(simple,8,false,true));
}
