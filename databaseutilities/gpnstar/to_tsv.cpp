// Convert a verified GPNM4471 intermediate to one Tabix row per covered base.
// C++17. Build on a little-endian host with IEEE float32.
#include <array>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
using namespace std;
int main(int argc, char** argv) {
    if (argc != 3) return 2;
    static_assert(sizeof(float) == 4 && numeric_limits<float>::is_iec559);
    string chrom(argv[1]);
    ifstream in(argv[2], ios::binary);
    char head[60];
    in.read(head, sizeof(head));
    if (!in || memcmp(head,"GPNM4471",8) || chrom != string(head+8, strnlen(head+8,4))
        || memcmp(head+12,"204d08a92bdf07117f5d869db667c45f9029ed48",40)) return 3;
    uint64_t length;
    memcpy(&length,head+52,8);
    if (!length || length>250000000) return 4;
    const string bases="ACGT";
    const string prefix="chr"+chrom+"\t";
    string alleles[4];
    for(int i=0;i<4;i++) alleles[i]="\t"+bases.substr(i,1)+"\t"+string(bases).erase(i,1);
    const string header="#chrom\tpos\tref\talts\tllr1\tabs1\tllr2\tabs2\tllr3\tabs3\n";
    fwrite(header.data(),1,header.size(),stdout);
    constexpr unsigned N=16384;
    char rows[25*N], out[256*N];
    uint64_t n=0;
    for (uint64_t start=0;start<length;start+=N) {
        unsigned size=min<uint64_t>(N,length-start);
        in.read(rows,size*25);
        if(!in) return 5;
        char* p=out;
        for(unsigned i=0;i<size;i++) {
            char* rec=rows+25*i;
            unsigned flag=static_cast<unsigned char>(*rec);
            if(!flag) continue;
            int r=int(flag&15)-1;
            if(r<0 || r>3 || (flag>>4)!=(15u^(1u<<r))) return 6;
            memcpy(p,prefix.data(),prefix.size()); p+=prefix.size();
            p=to_chars(p,p+16,start+i+1).ptr;
            memcpy(p,alleles[r].data(),alleles[r].size()); p+=alleles[r].size();
            for(int j=0;j<6;j++){
                float x;
                memcpy(&x,rec+1+4*j,4);
                if(!isfinite(x)) return 7;
                *p++='\t';
                auto v=to_chars(p,p+32,x,chars_format::general);
                if(v.ec!=errc()) return 8;
                p=v.ptr;
            }
            *p++='\n';
            ++n;
        }
        if(fwrite(out,1,p-out,stdout)!=size_t(p-out)) return 9;
    }
    if (in.peek()!=EOF || fflush(stdout)) return 10;
    cerr << "rows " << n << " alleles " << n*3 << endl;
}
