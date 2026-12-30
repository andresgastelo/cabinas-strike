#include "SpawnSpace.h"
#include <chrono>
#include <iostream>
#include <random>
using namespace Cabinas;
int main() {
    for (unsigned mode=0;mode<3;++mode) {
        std::vector<DeadPlayer> players;
        std::vector<SpawnVolume> pool;
        for (unsigned i=0;i<16;++i) players.push_back({i+1,1});
        // Separate slots or three isolated clusters of size 3, 3 and 2.
        for (unsigned i=0;i<8;++i)
            pool.push_back({i+1,mode?double(i/3)*200+i:double(i)*200,0,0,40,90});
        std::vector<RespawnRequest> rows(16,{5,100,std::vector<SpawnCandidate>(8,{200,true,true,true})});
        std::mt19937 rng(55);
        std::uint64_t checksum=0;
        const auto start=std::chrono::steady_clock::now();
        for (unsigned i=0;i<10000;++i) {
            if (mode==2) for (auto& row:rows)
                for (auto& point:row.points) point.CapsuleClear=(rng()%4)==0;
            SpatialReservations book;
            const auto tickets=book.Reserve(players,pool,rows).value();
            for (auto t:tickets) checksum=checksum*31+t.player.session*11+t.slot;
        }
        auto elapsed=std::chrono::steady_clock::now()-start;
        std::cout<<mode<<" "<<checksum<<" "
                 <<std::chrono::duration<double,std::micro>(elapsed).count()/10000<<" us/batch\n";
    }
}
