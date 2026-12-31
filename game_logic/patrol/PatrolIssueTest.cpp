#include "PatrolDispatch.h"
#include <cassert>
#ifdef NDEBUG
#error Enable assertions
#endif
using namespace Cabinas;
int main() {
    PatrolDispatch book;
    using Route=PatrolDispatch::Candidate;
    const Route ready{7,1,true,true};
    auto id=book.Open().value();
    auto reserve=[&]{return book.Request(id,1,{ready}).value();};
    int sent=0;
    auto send=[&](auto){++sent; return true;};
    auto probe=[&](auto){return ready;};
    for (auto bad:{Route{7,1,false,true},Route{7,1,true,false},Route{8,1,true,true},
                   Route{7,NAN,true,true},Route{7,-1,true,true}}) {
        auto t=reserve();
        assert(!book.Issue(t,[&](auto){return bad;},send));
        assert(!book.Current(t));
    }
    auto old=reserve();
    PatrolDispatch::Assignment replacement{};
    assert(!book.Issue(old,[&](auto t){
        assert(book.Release(t));
        replacement=reserve();
        return ready;
    },send));
    assert(!book.Issue(old,probe,send) && book.Current(replacement));
    assert(!book.Issue(replacement,probe,[](auto){return false;}));
    auto live=reserve();
    assert(book.Issue(live,[&](auto t){
        assert(!book.Issue(t,probe,send));
        return ready;
    },[&](auto t){
        assert(!book.Issue(t,probe,send));
        return send(t);
    }));
    assert(!book.Issue(live,probe,send) && sent==1 && book.Current(live));
    book.Resolve(id);
    assert(!book.Current(live));
    id=book.Open().value();
    auto late=reserve();
    assert(!book.Issue(late,probe,[&](auto t){
        assert(book.Release(t));
        replacement=reserve();
        return false;
    }));
    assert(book.Current(replacement));
}
